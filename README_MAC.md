# Plan A macOS 版

支持 Apple Silicon 和 Intel Mac。主程序只拉起并监听收银台，**不会自动点击订阅**；菜单保持常驻，换号会自动识别。

## 1. 准备 Python 和 ADB

建议 Python 3.10–3.12。使用 Homebrew 可执行：

```bash
brew install python@3.12
brew install --cask android-platform-tools
```

确认安装：

```bash
python3 --version
adb version
```

程序也会自动查找这些常见位置：

- `~/Library/Android/sdk/platform-tools/adb`
- `/opt/homebrew/bin/adb`
- `/usr/local/bin/adb`
- `/usr/bin/adb`

如 ADB 在其他位置，启动前指定：

```bash
export ADB_PATH="/你的路径/adb"
```

## 2. 准备 Android 设备

需要一台已 root 的 Android 手机或模拟器，并开启 ADB 调试。设备需安装 Google Play 和 Google One，登录目标账号并配置付款方式。

USB 连接后检查：

```bash
adb devices
```

网络 ADB 可先执行：

```bash
adb connect 设备IP:端口
```

Mac 版不依赖 Windows 的 MuMu 路径；USB 或网络 ADB 均可。

## 3. 启动

解压后进入项目目录，执行：

```bash
chmod +x PlanA_mac.command
./PlanA_mac.command
```

也可以在 Finder 中双击 `PlanA_mac.command`。首次运行会自动：

1. 在项目内创建 `.venv`，不影响系统 Python。
2. 安装 `requirements.txt` 中的 Frida 依赖。
3. 启动常驻中文菜单。

首次注入时还需要联网下载与电脑 Frida 版本一致的 Android frida-server。

## 4. 使用

- 菜单自动读取当前 Google 邮箱并匹配账号存档。
- 等待选择时会监听换号，执行命令前会再次确认账号。
- 每个阶段先监听并核对收银台，再提示你手动点击「订阅」。
- 已完成的订单会直接识别，不要求重复点击。
- 操作完成或失败后自动返回菜单，按 `0` 退出。

账号别名、购买令牌和订单缓存会在本机 `multiline-ultra-report/` 中重新生成。分享项目时请勿发送该目录。

## 5. 绑卡辅助填写

Mac 版同样支持菜单 `6`。先手动打开添加卡页面，脚本只辅助填写卡号、有效期和 CVV，不保存、不提交，也不会把卡片写入项目或日志。

## 6. 常见问题

**提示找不到 Python**：安装 Python 3，或设置 `PYTHON_BIN=/完整路径/python3`。

**提示找不到 adb**：安装 Android Platform Tools，或设置 `ADB_PATH`。

**提示没有设备/root**：检查 `adb devices`、USB 调试授权和设备 root 状态。

**双击无法启动**：改为在终端执行 `./PlanA_mac.command`，可直接查看错误输出。

## 7. 离线自检

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile multiline_ultra.py plan_a_device.py plan_a_menu.py card_fill.py
bash -n PlanA_mac.command
```
