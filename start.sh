#!/bin/bash
# ==========================================
# NasCortex 一键启动脚本（飞牛NAS SSH终端运行）
# ==========================================

# 1. 进入项目目录（实际路径按你的NAS位置修改）
cd /vol2/1000/dgj

# 2. 创建数据持久化目录
mkdir -p workspace_data/data
chmod -R 777 workspace_data

# 3. 确保 .env 存在
if [ ! -f .env ]; then
    echo "ERROR: .env 文件不存在！请先创建 .env 文件"
    exit 1
fi

# 4. 停止旧容器并重新构建启动
docker compose down 2>/dev/null
docker compose up -d --build

# 5. 查看启动状态
echo "================================"
echo "查看容器运行状态："
docker compose ps
echo "================================"
echo "查看实时日志（Ctrl+C 退出）："
docker compose logs -f