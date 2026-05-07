# Agent Web Shell

局域网多人 Web Agent 系统，支持多格式文件上传、本地/云端模型选择、RAGFlow 知识库、MCP 工具调用、记忆管理、安全确认和审计日志。

## 系统架构

```
用户浏览器 (Next.js + React)
    |
    v  HTTP/SSE
FastAPI 后端 (Python)
    |
    +-- Agent 编排器
    |     +-- Planner (结构化 DSL)
    |     +-- Executor (执行器)
    |     +-- 数据来源标注
    |
    +-- 模型路由器 (本地/云端)
    +-- RAGFlow 适配器
    +-- MCP 客户端管理器
    +-- 记忆管理器 (长期/短期)
    +-- 安全策略引擎
    +-- 审计日志
    +-- 文件处理管线
    |
    v
SQLite (MVP) / PostgreSQL (生产)
```

```mermaid
graph TD
    A[用户浏览器] -->|HTTP/SSE| B[Next.js 前端]
    B -->|API| C[FastAPI 后端]
    C --> D[Agent 编排器]
    D --> E[Planner]
    D --> F[Executor]
    D --> G[数据来源标注]
    C --> H[模型路由器]
    C --> I[RAGFlow 适配器]
    C --> J[MCP 客户端管理器]
    C --> K[记忆管理器]
    C --> L[安全策略引擎]
    C --> M[审计日志]
    C --> N[文件处理管线]
    H -->|本地| O[Ollama/LocalAI]
    H -->|云端| P[OpenAI 兼容 API]
    I --> Q[RAGFlow 服务]
    J --> R[文件系统 MCP]
    J --> S[办公 MCP]
    C --> T[(SQLite)]
```

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 20+
- (可选) Docker & Docker Compose
- (可选) RAGFlow 实例
- (可选) Ollama 本地模型

### 1. 克隆项目并配置

```bash
cd agent-web-shell
cp .env.example backend/.env
# 编辑 backend/.env 修改配置
```

### 2. 启动后端

```bash
cd backend
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

### 4. 打开浏览器

访问 `http://localhost:3000`

默认账号：`admin` / `admin`

### Docker Compose 部署

```bash
cp .env.example backend/.env
docker compose up -d
```

## 环境变量说明

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `SECRET_KEY` | `change-me...` | 会话密钥 |
| `ADMIN_USERNAME` | `admin` | 默认管理员用户名 |
| `ADMIN_PASSWORD` | `admin` | 默认管理员密码 |
| `DATABASE_URL` | `sqlite:///./data/agent.db` | 数据库连接 |
| `RAGFLOW_BASE_URL` | `http://127.0.0.1:9380` | RAGFlow API 地址 |
| `RAGFLOW_API_KEY` | (空) | RAGFlow API 密钥 |
| `MAX_UPLOAD_SIZE_MB` | `100` | 最大上传文件大小 |
| `SESSION_TTL_HOURS` | `24` | 会话过期时间 |
| `SHORT_TERM_TTL_HOURS` | `2` | 短期记忆过期时间 |
| `CONFIRMATION_TIMEOUT_MINUTES` | `5` | 确认超时时间 |

完整配置请参考 `.env.example`。

## RAGFlow 配置

如果 RAGFlow 已经部署：

1. 在 `.env` 中设置 `RAGFLOW_BASE_URL` 和 `RAGFLOW_API_KEY`
2. 可选设置 `RAGFLOW_DEFAULT_DATASET_ID`

### RAGFlow 管理命令

```bash
# 启动 RAGFlow
cd ${RAGFLOW_HOME:-/opt/ragflow}
docker compose -f docker/docker-compose.yml up -d

# 查看状态
docker compose -f docker/docker-compose.yml ps

# 查看日志
docker compose -f docker/docker-compose.yml logs -f

# 重启
docker compose -f docker/docker-compose.yml restart

# 停止
docker compose -f docker/docker-compose.yml down

# 健康检查
curl -fsS ${RAGFLOW_BASE_URL}/ || true
```

## 配置本地模型

1. 进入前端 **Models** 页面
2. 选择 provider（Ollama、OpenAI 兼容等）
3. 输入 base URL（如 Ollama：`http://localhost:11434`）
4. 输入模型名称（如 `qwen2.5:14b`）
5. 点击 **测试连接** 然后 **添加 Provider**

## 配置云端模型

1. 进入 **Models** 页面
2. 选择 "OpenAI Compatible" provider
3. 输入 base URL 和 API key
4. 输入模型名称
5. **重要**：云端模型默认不能访问用户文件。上传文件到云端需要用户显式确认。

## 文件系统 MCP 配置

1. 进入 **MCP** 页面
2. 添加新 server：
   - Name: `filesystem`
   - Command: `npx`
   - Args: `["-y", "@modelcontextprotocol/server-filesystem", "/path/to/workspace"]`
3. 启用该 server

所有文件系统操作默认需要用户确认。

## 记忆规则

- **低敏偏好**（语言、风格）自动存储
- **高敏数据**（邮箱、手机号、密码）需要用户确认
- 短期记忆 2 小时后过期
- 长期记忆按用户持久化
- 用户可查看、编辑、删除、导出记忆

## 安全确认规则

| 操作 | 风险等级 | 确认要求 |
|------|----------|----------|
| 普通聊天 | 低 | 无需确认 |
| RAG 检索 | 中 | 首次授权 |
| 读取长期记忆 | 低 | 无需确认 |
| 自动读取文件 | 高 | 需要确认 |
| 自动写入文件 | 高 | 需要确认 |
| 自动删除文件 | 极高 | 强确认 |
| MCP 文件系统读取 | 高 | 需要确认 |
| MCP 文件系统写入 | 高 | 需要确认 |
| 办公邮件发送 | 极高 | 强确认 |
| 上传到云端模型 | 极高 | 强确认 |

## 数据来源声明

每次回答必须包含数据来源：

```
答案：...

数据来源：
- [KB-1] 知识库：doc.pdf，第 3 页
- 长期记忆：memory_id=xxx
- MCP 工具：filesystem.read_text_file
- 模型通用知识
```

如果资料不足，系统会拒答。

## 审计日志

所有关键操作都会记录日志：
- 认证事件
- 文件上传/访问
- 模型调用
- RAGFlow 检索
- MCP 工具调用
- 记忆操作
- 安全确认
- 被阻止的操作

日志不包含敏感原文。

## 安全边界

- 每个用户独立 workspace
- 跨用户访问被阻止
- 敏感路径（`.env`、`~/.ssh`）被阻止
- 文件操作需要确认
- 云端文件上传需要强确认
- 所有命令经过 DSL 校验、权限检查、安全引擎、确认、日志流程

## 技术栈

### 前端
- Next.js 15
- React 19
- TypeScript
- Tailwind CSS

### 后端
- Python FastAPI
- Pydantic
- SQLAlchemy
- SQLite (MVP)

### Agent 层
- 自研编排器（不依赖 LangChain）
- 结构化 DSL 命令
- 安全策略引擎
- 数据来源标注引擎

## 项目结构

```
agent-web-shell/
  backend/
    app/
      main.py              # FastAPI 入口
      api/                  # API 路由
        auth.py             # 认证
        chat.py             # 对话
        files.py            # 文件
        models.py           # 模型
        memory.py           # 记忆
        ragflow.py          # RAGFlow
        mcp.py              # MCP
        logs.py             # 日志
        confirmations.py    # 确认
        admin.py            # 管理
      core/                 # 核心模块
        config.py           # 配置
        security.py         # 安全策略引擎
        audit.py            # 审计日志
        schemas.py          # 数据模型
        auth.py             # 认证依赖
      agent/                # Agent 核心
        orchestrator.py     # 编排器
        planner.py          # 规划器
        executor.py         # 执行器
        dsl.py              # DSL 校验
        source_attribution.py # 来源标注
      models/               # 模型层
        router.py           # 模型路由器
      rag/                  # RAG 层
        retrieval.py        # 检索引擎
        citations.py        # 引用格式化
      memory/               # 记忆层
        manager.py          # 记忆管理器
      mcp/                  # MCP 层
        client_manager.py   # 客户端管理
        registry.py         # 工具注册
      files/                # 文件层
        ingestion.py        # 处理管线
        parsers.py          # 解析器
      db/                   # 数据库
        database.py         # 连接
        models.py           # ORM 模型
    tests/                  # 测试
  frontend/
    app/                    # Next.js 页面
    components/             # React 组件
    lib/                    # API 客户端
  docker-compose.yml
  .env.example
```

## 常见问题

**Q: 可以用 PostgreSQL 替换 SQLite 吗？**
A: 在 `.env` 中将 `DATABASE_URL` 改为 `postgresql://...`

**Q: 如何添加更多 MCP server？**
A: 进入 Admin > MCP 页面，或直接操作数据库。

**Q: 用户之间能看到彼此的数据吗？**
A: 不能。每个用户有独立的 workspace、文件、记忆和日志。

**Q: RAGFlow 挂了会怎样？**
A: RAG 检索返回空结果。系统仍可通过模型知识和记忆工作。

**Q: 如何修改默认管理员密码？**
A: 登录后在 Admin 页面修改，或直接修改 `.env` 中的 `ADMIN_PASSWORD`。

**Q: 支持哪些文件格式？**
A: PDF、DOC、DOCX、TXT、MD、CSV、XLSX、PPT、PPTX、JPEG、PNG、GIF、TIF、EML、MSG、ZIP。

## 后续扩展路线图

- [ ] EML/MSG 文件解析
- [ ] ZIP 深度扫描和自动解压规则
- [ ] 图片和扫描 PDF 的 OCR
- [ ] Office 365 深度集成
- [ ] OIDC/LDAP/SSO 认证
- [ ] PostgreSQL 生产支持
- [ ] Redis 队列异步任务
- [ ] 多租户 RBAC
- [ ] MCP 市场
- [ ] 工作流编排
- [ ] 可视化 Agent 追踪
- [ ] WebSocket 实时通知
- [ ] 文件版本管理
- [ ] 导入/导出对话
