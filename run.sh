#!/bin/bash
# ==========================================
# NasCortex 本地一键启动（Mac / Linux）
# ==========================================

set -e

echo "=========================================="
echo " NasCortex 本地一键启动"
echo "=========================================="

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未检测到 python3，请先安装 Python 3.11+"
    exit 1
fi

# 复制本地配置
cp -f .env.local .env

# 创建工作目录
mkdir -p workspace/data

# 安装依赖（首次）
if [ ! -f .deps_installed ]; then
    echo "[首次运行] 正在安装依赖..."
    pip3 install -r requirements.txt --break-system-packages 2>/dev/null || pip3 install -r requirements.txt
    touch .deps_installed
fi

# 后台启动
echo "[启动] NasCortex 正在后台运行..."
echo "[访问] http://127.0.0.1:8000"
echo "[停止] 按 Ctrl+C 停止服务"
echo "=========================================="

# Mac 自动打开浏览器
if [[ "$OSTYPE" == "darwin"* ]]; then
    sleep 1 && open http://127.0.0.1:8000 &
fi

python3 main.py