from sqlalchemy.orm import Session
from app.db.models import RagflowDataset
from app.core.schemas import RagflowChunkOut
from app.core.config import settings
import httpx


class RetrievalEngine:
    async def search(
        self,
        db: Session,
        user_id: str,
        query: str,
        dataset_ids: list[str] = None,
        top_k: int = 5,
    ) -> list[RagflowChunkOut]:
        if not settings.RAGFLOW_API_KEY:
            return []

        # Get user's datasets
        if not dataset_ids:
            user_datasets = db.query(RagflowDataset).filter(RagflowDataset.user_id == user_id).all()
            dataset_ids = [d.ragflow_dataset_id for d in user_datasets]

        if not dataset_ids and settings.RAGFLOW_DEFAULT_DATASET_ID:
            dataset_ids = [settings.RAGFLOW_DEFAULT_DATASET_ID]

        if not dataset_ids:
            return []

        try:
            headers = {
                "Authorization": f"Bearer {settings.RAGFLOW_API_KEY}",
                "Content-Type": "application/json",
            }

            async with httpx.AsyncClient(timeout=settings.RAGFLOW_TIMEOUT_SECONDS) as client:
                resp = await client.post(
                    f"{settings.RAGFLOW_BASE_URL}/api/v1/retrieval",
                    headers=headers,
                    json={
                        "question": query,
                        "dataset_ids": dataset_ids,
                        "top_k": top_k,
                    },
                )

                if resp.status_code != 200:
                    return []

                data = resp.json()
                chunks = []

                for i, item in enumerate(data.get("data", {}).get("chunks", [])):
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

                return chunks

        except Exception:
            return []


retrieval_engine = RetrievalEngine()
