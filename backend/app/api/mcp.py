from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, McpServer, McpPermission
from app.core.schemas import McpServerCreate, McpServerOut, McpCallRequest
from app.core.auth import get_current_user, require_admin
from app.core.security import security_engine, SecurityCheckInput
from app.core.audit import audit_logger

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


@router.get("/servers", response_model=list[McpServerOut])
def list_servers(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(McpServer).all()


@router.post("/servers", response_model=McpServerOut)
def create_server(
    req: McpServerCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(McpServer).filter(McpServer.name == req.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Server name already exists")
    server = McpServer(
        name=req.name,
        type=req.type,
        command=req.command,
        args_json=req.args_json,
        env_json=req.env_json,
        enabled=req.enabled,
        risk_profile=req.risk_profile,
        notes=req.notes,
    )
    db.add(server)
    db.commit()
    db.refresh(server)
    return server


@router.get("/tools")
def list_tools(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    servers = db.query(McpServer).filter(McpServer.enabled == True).all()
    tools = []
    for server in servers:
        tools.append({
            "server_name": server.name,
            "server_id": server.id,
            "risk_profile": server.risk_profile,
            "tools": [
                {"name": "read_text_file", "description": "Read a text file", "risk": "high"},
                {"name": "list_directory", "description": "List directory contents", "risk": "high"},
                {"name": "write_file", "description": "Write to a file", "risk": "high"},
                {"name": "search_files", "description": "Search for files", "risk": "high"},
            ] if "filesystem" in server.name.lower() else [],
        })
    return tools


@router.post("/call")
async def call_tool(
    req: McpCallRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    server = db.query(McpServer).filter(McpServer.name == req.server_name).first()
    if not server:
        raise HTTPException(status_code=404, detail="MCP server not found")
    if not server.enabled:
        raise HTTPException(status_code=400, detail="MCP server is disabled")

    # Security check
    check = security_engine.check(SecurityCheckInput(
        user_id=user.id,
        operation="mcp.call",
        mcp_server=req.server_name,
        mcp_tool=req.tool_name,
        target_files=[req.arguments.get("path", "")] if "path" in req.arguments else [],
    ))

    if not check.allowed:
        raise HTTPException(status_code=403, detail=check.reason)

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="mcp.call",
        source="mcp",
        action=f"{req.server_name}.{req.tool_name}",
        input_summary=f"server={req.server_name}, tool={req.tool_name}",
        risk_level=check.risk_level.value,
    )

    return {
        "status": "pending_confirmation" if check.requires_confirmation else "executed",
        "risk_level": check.risk_level.value,
        "requires_confirmation": check.requires_confirmation,
        "requires_strong_confirmation": check.requires_strong_confirmation,
        "reason": check.reason,
    }
