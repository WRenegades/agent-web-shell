import hashlib
from pathlib import Path
from sqlalchemy.orm import Session
from app.db.models import File as FileModel, gen_id
from app.core.config import settings
from app.core.audit import audit_logger


class FileIngestion:
    def get_user_files(self, db: Session, user_id: str, conversation_id: str = None) -> list[FileModel]:
        q = db.query(FileModel).filter(FileModel.user_id == user_id)
        if conversation_id:
            q = q.filter(FileModel.conversation_id == conversation_id)
        return q.order_by(FileModel.created_at.desc()).all()

    def get_file(self, db: Session, file_id: str, user_id: str) -> FileModel | None:
        return db.query(FileModel).filter(
            FileModel.id == file_id,
            FileModel.user_id == user_id,
        ).first()

    def check_workspace_boundary(self, user_id: str, path: str) -> bool:
        normalized = Path(path).resolve()
        workspace = settings.get_user_workspace(user_id).resolve()
        return str(normalized).startswith(str(workspace))

    def compute_sha256(self, file_path: str) -> str:
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    def extract_metadata(self, file_path: str, mime_type: str) -> dict:
        metadata = {}
        try:
            p = Path(file_path)
            metadata["file_size"] = p.stat().st_size
            metadata["extension"] = p.suffix.lower()

            if "spreadsheet" in mime_type or mime_type in ("application/vnd.ms-excel", "text/csv"):
                metadata["needs_table_parse"] = True

            if mime_type == "application/pdf":
                metadata["needs_pdf_parse"] = True

            if mime_type.startswith("image/"):
                metadata["needs_ocr"] = True

            if "zip" in mime_type:
                metadata["needs_zip_inspection"] = True

        except Exception:
            pass
        return metadata


file_ingestion = FileIngestion()
