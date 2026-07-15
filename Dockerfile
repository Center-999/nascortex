# ==========================================
# NasCortex Dockerfile
# 飞牛NAS FnOS Docker 部署专用
# ==========================================

FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用源码
COPY . .

# 创建数据目录并设置权限（UID=1000）
RUN mkdir -p /workspace/data && chown -R 1000:1000 /workspace /app

# 切换到普通用户运行
USER 1000:1000

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["python", "main.py"]