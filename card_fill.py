#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Google Play 绑卡页面辅助填写：只填表，不保存、不提交、不持久化卡片。"""

import getpass
import re
import sys
from datetime import datetime

import plan_a_device as device
from multiline_ultra import configure_console


def luhn_valid(digits):
    total = 0
    parity = len(digits) % 2
    for index, char in enumerate(digits):
        value = int(char)
        if index % 2 == parity:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


def normalize_card_number(value):
    digits = re.sub(r"[\s-]", "", value)
    if not re.fullmatch(r"\d{12,19}", digits) or not luhn_valid(digits):
        raise ValueError("卡号格式或校验位不正确")
    return digits


def normalize_expiry(value):
    digits = re.sub(r"\D", "", value)
    if not re.fullmatch(r"(?:0[1-9]|1[0-2])(?:\d{2}|\d{4})", digits):
        raise ValueError("有效期格式应为 MM/YY")
    month = int(digits[:2])
    year = 2000 + int(digits[2:]) if len(digits) == 4 else int(digits[2:])
    now = datetime.now()
    if (year, month) < (now.year, now.month):
        raise ValueError("卡片有效期已过")
    return "%02d%02d" % (month, year % 100)


def normalize_cvv(value):
    if not re.fullmatch(r"\d{3,4}", value):
        raise ValueError("CVV 应为 3–4 位数字")
    return value


def _bounds(node):
    match = re.match(r"\[(\d+),(\d+)]\[(\d+),(\d+)]", node.attrib.get("bounds", ""))
    if not match:
        return None
    x1, y1, x2, y2 = map(int, match.groups())
    return (x1 + y1, (x1 + x2) // 2, (y1 + y2) // 2)


def form_fields(root):
    """返回页面前三个可输入字段：卡号、有效期、CVV。"""
    nodes = []
    for node in root.iter("node"):
        if "EditText" not in node.attrib.get("class", ""):
            continue
        if node.attrib.get("enabled", "true") != "true":
            continue
        bounds = _bounds(node)
        if bounds:
            nodes.append((bounds, node))
    nodes.sort(key=lambda item: item[0])
    if len(nodes) < 3:
        raise ValueError("未识别到卡号、有效期和 CVV 字段；请先手动打开添加卡页面")
    return [node for _, node in nodes[:3]]


def _tap(node):
    _, x, y = _bounds(node)
    device.sh("shell", "input tap %d %d" % (x, y))


def fill_card_form(fields, card_number, expiry, cvv):
    """只使用输入与 Tab 导航，不查找或点击任何保存按钮。"""
    _tap(fields[0])
    device.sh("shell", "input text " + card_number)
    device.sh("shell", "input keyevent 61")
    device.sh("shell", "input text " + expiry)
    device.sh("shell", "input keyevent 61")
    device.sh("shell", "input text " + cvv)


def main():
    configure_console()
    device.ADB = device.find_adb()
    device.pick_device()
    card_number = expiry = cvv = ""
    try:
        fields = form_fields(device._ui_root())
        print("已识别添加卡表单。输入不会在终端回显，也不会写入文件。")
        card_number = normalize_card_number(getpass.getpass("卡号："))
        expiry = normalize_expiry(getpass.getpass("有效期 MM/YY："))
        cvv = normalize_cvv(getpass.getpass("CVV："))
        fill_card_form(fields, card_number, expiry, cvv)
        print("已填写卡号、有效期和 CVV。请核对账单地址及其他字段，并手动点击「保存卡」。")
        return 0
    except (ValueError, RuntimeError) as exc:
        print("错误：%s" % exc)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\n已取消，未点击保存。")
        return 130
    finally:
        card_number = expiry = cvv = ""


if __name__ == "__main__":
    sys.exit(main())
