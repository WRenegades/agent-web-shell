from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, RagflowDataset
from app.core.schemas import RagflowSearchRequest, RagflowDatasetCreate, RagflowChunkOut
from app.core.auth import get_current_user, require_admin
from app.core.config import settings
from app.core.audit import audit_logger
import httpx

router = APIRouter(prefix="/api/ragflow", tags=["ragflow"])


async def _ragflow_request(method: str, path: str, json_data: dict = None, params: dict = None):
    headers = {
        "Authorization": f"Bearer {settings.RAGFLOW_API_KEY}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=settings.RAGFLOW_TIMEOUT_SECONDS) as client:
        resp = await client.request(
            method,
            f"{settings.RAGFLOW_BASE_URL}{path}",
            headers=headers,
            json=json_data,
            params=params,
        )
        return resp.json() if resp.status_code < 500 else {"error": resp.text}


@router.get("/status")
async def ragflow_status():
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{settings.RAGFLOW_BASE_URL}/")
            return {"status": "ok" if resp.status_code < 500 else "error", "url": settings.RAGFLOW_BASE_URL}
    except Exception as e:
        return {"status": "unreachable", "url": settings.RAGFLOW_BASE_URL, "error": str(e)[:200]}


@router.post("/start")
async def ragflow_start(admin: User = Depends(require_admin)):
    import subprocess
    ragflow_home = settings.RAGFLOW_HOME if hasattr(settings, "RAGFLOW_HOME") else "/opt/ragflow"
    try:
        result = subprocess.run(
            ["docker", "compose", "-f", "docker/docker-compose.yml", "up", "-d"],
            cwd=ragflow_home,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {"status": "ok" if result.returncode == 0 else "error", "output": result.stdout + result.stderr}
    except Exception as e:
        return {"status": "error", "error": str(e)}


@router.post("/restart")
async def ragflow_restart(admin: User = Depends(require_admin)):
    import subprocess
    ragflow_home = settings.RAGFLOW_HOME if hasattr(settings, "RAGFLOW_HOME") else "/opt/ragflow"
    try:
        result = subprocess.run(
            ["docker", "compose", "-f", "docker/docker-compose.yml", "restart"],
            cwd=ragflow_home,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {"status": "ok" if result.returncode == 0 else "error", "output": result.stdout + result.stderr}
    except Exception as e:
        return {"status": "error", "error": str(e)}


@router.post("/search", response_model=list[RagflowChunkOut])
async def ragflow_search(
    req: RagflowSearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dataset_ids = req.dataset_ids or []
    if not dataset_ids:
        user_datasets = db.query(RagflowDataset).filter(RagflowDataset.user_id == user.id).all()
        dataset_ids = [d.ragflow_dataset_id for d in user_datasets]

    if not dataset_ids and settings.RAGFLOW_DEFAULT_DATASET_ID:
        dataset_ids = [settings.RAGFLOW_DEFAULT_DATASET_ID]

    if not dataset_ids:
        return []

    try:
        result = await _ragflow_request(
            "POST",
            "/api/v1/retrieval",
            json_data={
                "question": req.query,
                "dataset_ids": dataset_ids,
                "top_k": req.top_k,
            },
        )

        chunks = []
        for i, item in enumerate(result.get("data", {}).get("chunks", [])):
            chunks.append(RagflowChunkOut(
                citation_id=f"KB-{i + 1}",
                chunk_id=item.get("chunk_id", ""),
                dataset_id=item.get("dataset_id", ""),
                document_id=item.get("document_id", ""),
                file_id=item.get("doc_id"),
                file_name=item.get("document_keyword"),
                page=item.get("page_num"),
                section=item.get("section"),
                score=item.get("similarity", 0.0),
                text=item.get("content", ""),
                source_type="user_ragflow",
            ))

        audit_logger.log(
            db,
            user_id=user.id,
            event_type="ragflow.search",
            source="ragflow",
            action="search",
            input_summary=f"query={req.query[:100]}, datasets={len(dataset_ids)}",
            output_summary=f"chunks={len(chunks)}",
        )

        return chunks
    except Exception as e:
        audit_logger.log(
            db,
            user_id=user.id,
            event_type="ragflow.search",
            source="ragflow",
            action="search",
            status="failed",
            error=str(e)[:200],
        )
        return []


@router.get("/datasets", response_model=list[dict])
def list_datasets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    datasets = db.query(RagflowDataset).filter(
        (RagflowDataset.user_id == user.id) | (RagflowDataset.scope == "internal")
    ).all()
    return [
        {"id": d.id, "ragflow_dataset_id": d.ragflow_dataset_id, "name": d.name, "scope": d.scope}
        for d in datasets
    ]


@router.post("/datasets")
async def create_dataset(
    req: RagflowDatasetCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = await _ragflow_request(
            "POST",
            "/api/v1/datasets",
            json_data={"name": f"{user.id}_{req.name}"},
        )
        ragflow_id = result.get("data", {}).get("id", "")
        dataset = RagflowDataset(
            user_id=user.id,
            ragflow_dataset_id=ragflow_id,
            name=req.name,
            scope=req.scope,
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        return {"id": dataset.id, "ragflow_dataset_id": ragflow_id, "name": req.name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)[:200])
