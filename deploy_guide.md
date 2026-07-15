# NasCortex 飞牛NAS部署操作说明

## 一、前置准备

1. 飞牛NAS 已安装并开启 **Docker** 功能
2. NAS 上有可用存储空间（建议至少预留 1GB）
3. 拥有外部 LLM API 密钥（如 OpenAI、DeepSeek、Gemini 等兼容 `/v1/chat/completions` 的接口）

## 二、项目文件准备

将以下文件完整上传到飞牛NAS的同一目录（例如 `/vol1/@apps/nascortex/`）：

```
nascortex/
├── docker-compose.yml
├── Dockerfile
├── .env
├── requirements.txt
├── main.py
├── llm_client.py
├── tools.py
├── agent.py
├── database.py
├── webui.py
└── templates/
    └── index.html
```

## 三、配置环境变量

复制 `.env.example` 为 `.env`，并填写你的 LLM API 信息：

```bash
cp .env.example .env
nano .env
```

关键配置项：

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `LLM_API_URL` | LLM API 地址 | `https://api.openai.com/v1/chat/completions` |
| `LLM_API_KEY` | 你的 API 密钥 | `sk-xxxxxxxxxxxxxxxx` |
| `LLM_MODEL` | 模型名称 | `gpt-4o-mini` / `deepseek-chat` |

其他配置保持默认即可。

## 四、创建数据持久化目录

在NAS上创建容器外挂载目录，并设置权限：

```bash
mkdir -p /vol1/@apps/nascortex/workspace/data
chmod -R 777 /vol1/@apps/nascortex/workspace
```

> 注意：该目录将映射到容器内的 `/workspace`，所有AI操作的数据、文件、SQLite数据库都会保存在这里。

## 五、构建并启动容器

进入项目目录，执行：

```bash
cd /vol1/@apps/nascortex
docker-compose up -d --build
```

等待构建完成后，查看容器状态：

```bash
docker-compose ps
docker-compose logs -f
```

## 六、访问 WebUI

在浏览器中打开：

```
http://<你的NAS局域网IP>:8000
```

例如：`http://192.168.1.100:8000`

## 七、常用维护命令

| 操作 | 命令 |
|------|------|
| 查看日志 | `docker-compose logs -f` |
| 停止服务 | `docker-compose down` |
| 重启服务 | `docker-compose restart` |
| 更新重建 | `docker-compose up -d --build` |
| 进入容器 | `docker exec -it nascortex /bin/bash` |

## 八、安全说明

1. **路径沙箱**：所有文件操作强制限制在 `/workspace` 目录内，包含 `../` 的路径会被拦截
2. **无删除功能**：阶段一版本不提供任何文件删除工具，防止误删数据
3. **普通用户运行**：容器内以 UID=1000 运行，非 root 权限
4. **内网访问**：默认仅监听 `8000` 端口，建议配合NAS内网环境使用，不外暴露公网

## 九、故障排查

| 现象 | 可能原因 | 解决方法 |
|------|---------|---------|
| 无法访问WebUI | 端口被占用或防火墙 | 检查 `docker-compose ps`，确认端口映射 |
| LLM无响应 | API密钥错误或网络不通 | 检查 `.env` 配置，查看容器日志 |
| 文件操作失败 | 目录权限不足 | 确认 `/vol1/@apps/nascortex/workspace` 权限为 777 |
| 会话历史丢失 | 未正确挂载持久化目录 | 检查 `docker-compose.yml` volumes 配置 |

## 十、阶段一功能边界确认

已实现：
- WebUI 聊天交互
- SQLite 会话持久化
- list_dir / read_file / mkdir / write_file / move_file 工具
- 路径安全白名单校验
- Docker 容器化部署

未实现（阶段二及以后规划）：
- 向量数据库 / RAG 长期记忆
- 远程桌面控制 / GUI 自动化
- 定时任务 / 消息机器人
- 公网访问 / 内网穿透
- 文件删除功能
