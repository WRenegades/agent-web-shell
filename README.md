# Agent Web Shell

LAN multi-user Web Agent system with file upload, local/cloud model selection, RAGFlow knowledge base, MCP tool calling, memory management, security confirmation, and audit logging.

[中文文档](README_zh.md)

## Architecture

```
User Browser (Next.js + React)
    |
    v  HTTP/SSE
FastAPI Backend (Python)
    |
    +-- Agent Orchestrator
    |     +-- Planner (structured DSL)
    |     +-- Executor
    |     +-- Source Attribution
    |
    +-- Model Router (local/cloud)
    +-- RAGFlow Adapter
    +-- MCP Client Manager
    +-- Memory Manager (short/long-term)
    +-- SecurityPolicyEngine
    +-- AuditLogger
    +-- File Ingestion Pipeline
    |
    v
SQLite (MVP) / PostgreSQL (production)
```

```mermaid
graph TD
    A[User Browser] -->|HTTP/SSE| B[Next.js Frontend]
    B -->|API| C[FastAPI Backend]
    C --> D[Agent Orchestrator]
    D --> E[Planner]
    D --> F[Executor]
    D --> G[Source Attribution]
    C --> H[Model Router]
    C --> I[RAGFlow Adapter]
    C --> J[MCP Client Manager]
    C --> K[Memory Manager]
    C --> L[SecurityPolicyEngine]
    C --> M[AuditLogger]
    C --> N[File Ingestion]
    H -->|local| O[Ollama/LocalAI]
    H -->|cloud| P[OpenAI-compatible API]
    I --> Q[RAGFlow Server]
    J --> R[Filesystem MCP]
    J --> S[Office MCP]
    C --> T[(SQLite)]
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- (Optional) Docker & Docker Compose
- (Optional) RAGFlow instance
- (Optional) Ollama for local models

### 1. Clone and configure

```bash
cd agent-web-shell
cp .env.example backend/.env
# Edit backend/.env with your settings
```

### 2. Start backend

```bash
cd backend
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Start frontend

```bash
cd frontend
npm install
npm run dev
```

### 4. Open browser

Navigate to `http://localhost:3000`

Default credentials: `admin` / `admin`

### Docker Compose

```bash
cp .env.example backend/.env
docker compose up -d
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | `change-me...` | JWT/session secret |
| `ADMIN_USERNAME` | `admin` | Default admin username |
| `ADMIN_PASSWORD` | `admin` | Default admin password |
| `DATABASE_URL` | `sqlite:///./data/agent.db` | Database connection |
| `RAGFLOW_BASE_URL` | `http://127.0.0.1:9380` | RAGFlow API URL |
| `RAGFLOW_API_KEY` | (empty) | RAGFlow API key |
| `MAX_UPLOAD_SIZE_MB` | `100` | Max file upload size |
| `SESSION_TTL_HOURS` | `24` | Session expiry |

See `.env.example` for all variables.

## RAGFlow Configuration

If RAGFlow is already deployed:

1. Set `RAGFLOW_BASE_URL` and `RAGFLOW_API_KEY` in `.env`
2. Optionally set `RAGFLOW_DEFAULT_DATASET_ID`

### RAGFlow Management Commands

```bash
# Start RAGFlow
cd ${RAGFLOW_HOME:-/opt/ragflow}
docker compose -f docker/docker-compose.yml up -d

# Check status
docker compose -f docker/docker-compose.yml ps

# View logs
docker compose -f docker/docker-compose.yml logs -f

# Restart
docker compose -f docker/docker-compose.yml restart

# Stop
docker compose -f docker/docker-compose.yml down

# Health check
curl -fsS ${RAGFLOW_BASE_URL}/ || true
```

## Configuring Local Models

1. Go to **Models** page in the web UI
2. Select provider (Ollama, OpenAI-compatible, etc.)
3. Enter base URL (e.g., `http://localhost:11434` for Ollama)
4. Enter model name (e.g., `qwen2.5:14b`)
5. Click **Test Connection** then **Add Provider**

## Configuring Cloud Models

1. Go to **Models** page
2. Select "OpenAI Compatible" provider
3. Enter base URL and API key
4. Enter model name
5. **Important**: Cloud models cannot access user files by default. File upload to cloud requires explicit user confirmation.

## Filesystem MCP Configuration

1. Go to **MCP** page
2. Add a new server:
   - Name: `filesystem`
   - Command: `npx`
   - Args: `["-y", "@modelcontextprotocol/server-filesystem", "/path/to/workspace"]`
3. Enable the server

All filesystem operations require user confirmation by default.

## Memory Rules

- **Low-sensitivity** preferences (language, style) are auto-stored
- **High-sensitivity** data (email, phone, passwords) requires user confirmation
- Short-term memory expires after 2 hours
- Long-term memory persists per user
- Users can view, edit, delete, and export memories

## Security Confirmation Rules

| Operation | Risk Level | Confirmation |
|-----------|-----------|--------------|
| Normal chat | Low | None |
| RAG search | Medium | First-time auth |
| Read long-term memory | Low | None |
| Auto-read file | High | Required |
| Auto-write file | High | Required |
| Auto-delete file | Critical | Strong confirmation |
| MCP filesystem read | High | Required |
| MCP filesystem write | High | Required |
| Office email send | Critical | Strong confirmation |
| Upload to cloud model | Critical | Strong confirmation |

## Data Source Attribution

Every response includes data sources:

```
Answer: ...

Sources:
- [KB-1] Knowledge base: doc.pdf, page 3
- Long-term memory: memory_id=xxx
- MCP tool: filesystem.read_text_file
- Model general knowledge
```

If data is insufficient, the system refuses to answer.

## Audit Logging

All critical operations are logged:
- Auth events
- File uploads/access
- Model calls
- RAGFlow searches
- MCP tool calls
- Memory operations
- Security confirmations
- Blocked operations

Logs never contain sensitive raw content.

## Security Boundaries

- Each user has isolated workspace
- Cross-user access is blocked
- Sensitive paths (`.env`, `~/.ssh`) are blocked
- File operations require confirmation
- Cloud file upload requires strong confirmation
- All commands go through DSL validation, permission check, security engine, confirmation, logging

## FAQ

**Q: Can I use PostgreSQL instead of SQLite?**
A: Change `DATABASE_URL` in `.env` to `postgresql://...`

**Q: How do I add more MCP servers?**
A: Go to Admin > MCP page, or add to the database directly.

**Q: Can users see each other's data?**
A: No. Each user has isolated workspace, files, memory, and logs.

**Q: What happens if RAGFlow is down?**
A: RAG search returns empty results. The system still works with model knowledge and memory.

## Roadmap

- [ ] EML/MSG file parsing
- [ ] ZIP deep scan and auto-extraction rules
- [ ] OCR for images and scanned PDFs
- [ ] Office 365 deep integration
- [ ] OIDC/LDAP/SSO authentication
- [ ] PostgreSQL production support
- [ ] Redis queue for async tasks
- [ ] Multi-tenant RBAC
- [ ] MCP marketplace
- [ ] Workflow orchestration
- [ ] Visual Agent trace
- [ ] WebSocket real-time notifications
- [ ] File versioning
- [ ] Export/import conversations
