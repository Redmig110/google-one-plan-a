#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "未找到 Python 3。请先安装 Python 3.9+，或设置 PYTHON_BIN。"
    exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
    echo "首次运行：创建 Mac 虚拟环境…"
    "$PYTHON_BIN" -m venv .venv
fi

PYTHON=".venv/bin/python"
if ! "$PYTHON" -c "import frida" >/dev/null 2>&1; then
    echo "首次运行：安装 Python 依赖…"
    "$PYTHON" -m pip install --upgrade pip
    "$PYTHON" -m pip install -r requirements.txt
fi

exec "$PYTHON" plan_a_menu.py
