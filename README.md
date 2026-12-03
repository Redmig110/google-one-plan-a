# Google One Plan A 助手

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![tests](https://github.com/Redmig110/google-one-plan-a/actions/workflows/tests.yml/badge.svg)](https://github.com/Redmig110/google-one-plan-a/actions/workflows/tests.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS-lightgrey.svg)]()

一个**非官方**的 Google One 订阅流程辅助工具。通过 ADB 与 Frida 调用 Android Billing 9.1.0，提供收银台监听、订单回查、多账号状态管理和断线恢复，支持 Windows 与 macOS 控制端。

> **重要说明**
>
> - 本项目与 Google 无任何隶属或合作关系。
> - 不提供破解权益、支付绕过、免费订阅或自动购买。
> - 「订阅」始终由用户在设备上手动点击，实际商品、税费、价格和生效日期以 Play 收银台为准。
> - `WITHOUT_PRORATION` 产生的当期 0 元通常是**延期收费，不是免费**；后续账单仍可能按完整价格收取。
> - 仅在你拥有并获准操作的账号与设备上使用，并遵守当地规则及平台条款。

## 功能

| 功能 | 说明 |
| --- | --- |
| 三阶段流程 | `30GB + Gmail Add On → 30GB + AI Ultra → AI Ultra` |
| 收银台监听 | 自动识别商品、金额和生效日期，页面不符合预期时不引导点击 |
| 订单并行监听 | 页面与订单库同时检测，提前完成订阅也能识别，避免重复点击 |
| Billing 断线恢复 | 连接断开后自动重连，并继续处理排队查询 |
| 多账号状态 | 按邮箱自动匹配独立 JSON 状态文件，新账号自动分配数字别名 |
| 常驻菜单 | 完成、失败或中断后自动返回，无需反复启动 |
| 换号监听 | 等待选择时检测账号变化，执行命令前再次强制确认 |
| 防误恢复 | 本地漏记但订单已完成时只补状态，不重新拉起收银台 |
| 跨平台 | Windows Bat、macOS `.command`，支持 USB 或网络 ADB |
| 绑卡辅助（实验性） | 仅辅助填写卡号、有效期和 CVV，不保存、不提交、不处理银行验证 |

## 工作流程

```text
启动并连接设备
  ↓
识别当前 Google 账号、匹配本地状态
  ↓
查询 ProductDetails / Offers
  ↓
拉起 Play 收银台
  ↓
同时监听：收银台页面 + 当前账号订单库
  ├─ 已有完成订单 → 直接保存状态，禁止重复点击
  └─ 页面核对通过 → 提示用户手动点击「订阅」
  ↓
订单入库、保存 purchaseToken 与阶段
  ↓
继续下一阶段或返回常驻菜单
```

### 三个阶段

| 阶段 | 商品变化 | 说明 |
| --- | --- | --- |
| `initial` | 新增 `g1.30gb + g1.workspace_addon` | 第一阶段订阅 |
| `add-ultra` | 保留 30GB，将 Gmail Add On 替换为 `g1.ai.pro` | 使用 item 级替换参数 |
| `strip-base` | 移除 30GB，只保留 Ultra | Ultra 自身 `KEEP_EXISTING`，不设置 offerToken，也不设置全局替换模式 |

第三步可能是延期生效：当前周期仍显示 `30GB + Ultra`，但下次付款只包含 Ultra。请以 Play 订阅页的实际账单为准。

## 环境要求

### 控制端

- Windows 或 macOS
- Python 3.9+，建议 Python 3.10–3.12
- Android Platform Tools（ADB）
- 首次安装依赖与下载 frida-server 时需要联网

### Android 设备

- 已 root 的 Android 手机或模拟器
- 已开启 ADB 调试
- 已安装 Google Play 与 Google One
- 已登录目标 Google 账号并配置付款方式
- 开始 `initial` 前，账号不应已有目标组合订阅

## 快速开始

### 获取源码

```bash
git clone https://github.com/Redmig110/google-one-plan-a.git
cd google-one-plan-a
```

也可以下载仓库 ZIP 后解压使用。

### Windows

1. 安装 Python、ADB 和项目依赖：

   ```bat
   python -m pip install -r requirements.txt
   ```

2. 确认设备连接：

   ```bat
   adb devices
   ```

3. 双击：

   ```text
   PlanA_30GB_Gmail_to_Ultra.bat
   ```

### macOS

Apple Silicon 与 Intel Mac 均可。首次运行会自动创建 `.venv` 并安装依赖：

```bash
chmod +x PlanA_mac.command
./PlanA_mac.command
```

详细安装、Homebrew 和 ADB 配置见 [README_MAC.md](README_MAC.md)。

### 自定义 ADB 路径

```bash
# macOS / Linux 控制端
export ADB_PATH="/完整路径/adb"
```

```bat
:: Windows
set ADB_PATH=C:\完整路径\adb.exe
```

## 菜单

| 选项 | 作用 |
| --- | --- |
| `1` | 只读查看 Offers 和当前订阅 |
| `2` | 执行完整三阶段，自动跳过已完成阶段 |
| `3` | 从第 1 步继续 |
| `4` | 从第 2 步继续 |
| `5` | 从第 3 步继续 |
| `6` | 实验性绑卡辅助填写，不保存、不提交 |
| `0` | 退出常驻菜单 |

所有订阅阶段均**不需要在终端输入 `y`**。你只需要在脚本明确提示后，手动点击设备上的「订阅」。

## 账号与隐私

- 菜单显示“别名 → 邮箱 → 完成阶段”，无需记住数字别名。
- 等待选择时每 2 秒检测一次换号，执行命令前再确认一次。
- 订单状态保存在本机 `multiline-ultra-report/`。
- 该目录包含邮箱、purchaseToken 和订单缓存，已在 `.gitignore` 中排除，**不要分享或提交**。
- 绑卡输入在终端隐藏，不写入项目文件；最终保存与银行验证始终由用户完成。
- 不提供批量存卡、自动提交卡片或验证绕过。

## 故障排查

| 现象 | 处理方式 |
| --- | --- |
| Play 启动即崩溃 | 旧版 Frida preload 可能污染 zygote。当前版本使用 `-P --disable-preload`，停止残留 frida-server 后再启动 Play，不要先清 Play 数据 |
| 第 2 步一直查询 Offers | 当前版本会在 Billing 断开后自动重连；请更新到最新代码 |
| 已订阅但仍等待页面 | 页面与订单库现已并行监听；已入库订单会直接补记，不要重复点击 |
| 换号后仍显示旧邮箱 | 当前版本会在后台刷新，并在执行前再次确认账号 |
| 找不到 ADB | 安装 Platform Tools，或设置 `ADB_PATH` |
| 无法读取订单库 | 检查 root、当前 Google 账号和 Play 缓存；不要复制其他账号的 token |

## 开发与测试

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m py_compile multiline_ultra.py plan_a_device.py plan_a_menu.py card_fill.py
bash -n PlanA_mac.command
python -m zipfile -t modules/module_910.apk
```

测试不连接真实设备，不发起购买，也不使用真实卡片或账号。GitHub Actions 会在 Ubuntu、Windows 和 macOS 上运行离线测试。

## 项目结构

```text
.
├── multiline_ultra.py          # Billing 流程、监听、订单与状态管理
├── plan_a_device.py           # ADB、root、Frida 与 Android UI
├── plan_a_menu.py             # 常驻菜单、账号匹配与换号监听
├── card_fill.py               # 实验性绑卡辅助，不保存、不提交
├── PlanA_30GB_Gmail_to_Ultra.bat
├── PlanA_mac.command
├── modules/module_910.apk      # Android Billing 9.1.0 模块
├── tests/                     # 离线单元测试
├── README_MAC.md              # macOS 详细说明
└── LICENSE                    # MIT
```

## 贡献

欢迎提交聚焦以下方向的 Issue 或 Pull Request：

- 提升页面与订单识别稳定性
- 改善多账号恢复与错误诊断
- 完善 Windows / macOS 文档与离线测试

请不要提交真实账号、订单库、购买令牌、卡片信息或其他个人数据。

## License

基于 [MIT License](LICENSE) 开源。使用本项目产生的订阅、费用及账号操作由使用者自行负责。
