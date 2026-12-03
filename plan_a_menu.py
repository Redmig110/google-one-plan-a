"""Plan A 中文多账号常驻菜单，由 ASCII 批处理启动器调用。"""

import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

from multiline_ultra import configure_console

STAGES = {
    "1": "inspect",
    "2": "auto",
    "3": "initial",
    "4": "add-ultra",
    "5": "strip-base",
    "6": "card-fill",
}
STAGE_LABELS = {
    "initial": "第 1 步已完成",
    "add-ultra": "第 2 步已完成",
    "strip-base": "第 3 步已完成",
}


def load_state_index(report_dir):
    """读取别名、邮箱和阶段；损坏或尚未绑定账号的文件不参与自动匹配。"""
    records = []
    for path in Path(report_dir).glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            account = str(data.get("account") or "").strip()
            if not account:
                continue
            records.append({
                "alias": path.stem,
                "account": account,
                "last_stage": str(data.get("last_stage") or ""),
                "mtime": path.stat().st_mtime,
            })
        except (OSError, ValueError, TypeError):
            continue
    return records


def resolve_alias(records, current_account):
    """匹配当前邮箱；同邮箱多份存档取最近更新，新邮箱分配下一个数字别名。"""
    matches = [
        row for row in records
        if row["account"].lower() == current_account.lower()
    ]
    if matches:
        chosen = max(matches, key=lambda row: row["mtime"])
        return chosen["alias"], chosen, len(matches)
    numbers = [int(row["alias"]) for row in records if row["alias"].isdigit()]
    return str(max(numbers or [0]) + 1), None, 0


def detect_current_account(quiet=False):
    """只读 ADB 账号信息；失败时回退到手动别名，不影响菜单使用。"""
    try:
        import plan_a_device as device
        device.ADB = device.find_adb()
        device.pick_device(quiet=quiet)
        return device.current_google_account()
    except (Exception, SystemExit) as exc:
        if not quiet:
            print("无法自动读取当前 Google 账号：%s" % exc)
        return ""


def print_saved_accounts(records):
    if not records:
        return
    print("已保存的账号：")
    ordered = sorted(
        records,
        key=lambda row: (0, int(row["alias"])) if row["alias"].isdigit()
        else (1, row["alias"]),
    )
    for row in ordered:
        stage = STAGE_LABELS.get(row["last_stage"], row["last_stage"] or "尚未完成阶段")
        print("  别名 %-12s %s | %s" % (row["alias"], row["account"], stage))
    print()


def watch_account_changes(base, initial_account, stop_event):
    """菜单等待输入时轮询换号，只提示；执行前还会再做一次强制确认。"""
    last_account = initial_account
    while not stop_event.wait(2):
        current = detect_current_account(quiet=True)
        if not current or current.lower() == last_account.lower():
            continue
        records = load_state_index(base / "multiline-ultra-report")
        alias, matched, _ = resolve_alias(records, current)
        stage = (
            STAGE_LABELS.get(matched["last_stage"], matched["last_stage"] or "尚未完成阶段")
            if matched else "新账号"
        )
        print(
            "\n检测到换号：%s | 自动匹配别名 %s（%s）\n请选择 [0-6]：" % (
                current, alias, stage,
            ),
            flush=True,
        )
        last_account = current


def print_menu():
    print("\n" + "=" * 60)
    print("  30GB + Gmail → 30GB + AI Ultra → AI Ultra")
    print("  常驻菜单：操作结束自动返回，订阅始终由你手动点击")
    print("=" * 60)
    print("\n  1. 查看 Offer 和当前订阅（只读）")
    print("  2. 执行完整三阶段")
    print("  3. 从第 1 步继续")
    print("  4. 从第 2 步继续")
    print("  5. 从第 3 步继续")
    print("  6. 绑卡辅助填写（不保存、不提交）")
    print("  0. 退出\n")


def menu_iteration(base):
    """执行一轮菜单；返回 0 表示退出，返回 None 表示继续常驻。"""
    print_menu()
    records = load_state_index(base / "multiline-ultra-report")
    print_saved_accounts(records)
    current_account = detect_current_account()
    if current_account:
        alias, matched, match_count = resolve_alias(records, current_account)
        print("当前 Google 账号：%s" % current_account)
        if matched:
            stage = STAGE_LABELS.get(matched["last_stage"], matched["last_stage"] or "尚未完成阶段")
            print("自动匹配别名：%s（%s）" % (alias, stage))
            if match_count > 1:
                print("该邮箱有多个别名，已选择最近更新的存档。")
        else:
            print("这是新账号，已自动分配别名：%s" % alias)
    else:
        alias = input("请输入账号别名（字母/数字/_/-）：").strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]+", alias):
            print("别名无效，只能使用字母、数字、下划线和短横线，且不能为空。")
            return None

    stop_event = threading.Event()
    watcher = None
    if current_account:
        watcher = threading.Thread(
            target=watch_account_changes,
            args=(base, current_account, stop_event),
            daemon=True,
        )
        watcher.start()
    try:
        choice = input("请选择 [0-6]：").strip()
    finally:
        stop_event.set()
        if watcher:
            watcher.join(timeout=3)
    if choice == "0":
        print("已退出常驻菜单。")
        return 0
    if choice not in STAGES:
        print("无效选择，请输入 0-6。")
        return None

    latest_account = detect_current_account()
    if latest_account:
        records = load_state_index(base / "multiline-ultra-report")
        alias, matched, _ = resolve_alias(records, latest_account)
        stage = (
            STAGE_LABELS.get(matched["last_stage"], matched["last_stage"] or "尚未完成阶段")
            if matched else "新账号"
        )
        print("执行前确认：%s | 别名 %s（%s）" % (latest_account, alias, stage))

    if STAGES[choice] == "card-fill":
        command = [sys.executable, str(base / "card_fill.py")]
    else:
        state = Path("multiline-ultra-report") / (alias + ".json")
        print("状态文件：%s" % state)
        command = [
            sys.executable,
            str(base / "multiline_ultra.py"),
            "--stage", STAGES[choice],
            "--state", str(state),
        ]
    try:
        result = subprocess.call(command, cwd=str(base))
    except KeyboardInterrupt:
        print("\n当前操作已中断，自动返回主菜单。", flush=True)
        return None
    print(
        "本次操作已完成，自动返回主菜单。"
        if result == 0 else
        "本次操作已结束（代码 %s），自动返回主菜单，可检查后重试。" % result,
        flush=True,
    )
    return None


def main():
    configure_console()
    if os.name == "nt":
        os.system("title Plan A 多账号下单")
    base = Path(__file__).resolve().parent
    try:
        while True:
            result = menu_iteration(base)
            if result is not None:
                return result
    except (EOFError, KeyboardInterrupt):
        print("\n已退出常驻菜单。")
        return 130


if __name__ == "__main__":
    sys.exit(main())
