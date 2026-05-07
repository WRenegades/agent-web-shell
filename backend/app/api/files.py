import hashlib
import os
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File as FastAPIFile, Form
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, File as FileModel
from app.core.schemas import FileOut
from app.core.auth import get_current_user
from app.core.config import settings
from app.core.audit import audit_logger

router = APIRouter(prefix="/api/files", tags=["files"])

ALLOWED_MIME_PREFIXES = [
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats",
    "application/vnd.ms-excel",
    "application/vnd.ms-powerpoint",
    "text/",
    "image/jpeg", "image/png", "image/gif", "image/tiff",
    "message/rfc822",
    "application/zip",
    "application/x-zip-compressed",
    "text/csv",
    "text/markdown",
]


def _detect_mime(file_path: str, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    mime_map = {
        ".pdf": "application/pdf",
        ".doc": "application/msword",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xls": "application/vnd.ms-excel",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".ppt": "application/vnd.ms-powerpoint",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".txt": "text/plain",
        ".md": "text/markdown",
        ".csv": "text/csv",
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".tif": "image/tiff", ".tiff": "image/tiff",
        ".eml": "message/rfc822",
        ".msg": "application/vnd.ms-outlook",
        ".zip": "application/zip",
    }
    return mime_map.get(ext, "application/octet-stream")


@router.post("/upload", response_model=list[FileOut])
async def upload_files(
    files: list[UploadFile] = FastAPIFile(...),
    conversation_id: str = Form(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if len(files) > settings.MAX_FILES_PER_UPLOAD:
        raise HTTPException(status_code=400, detail=f"Max {settings.MAX_FILES_PER_UPLOAD} files per upload")

    upload_dir = settings.get_user_uploads(user.id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for upload_file in files:
        content = await upload_file.read()
        if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"File {upload_file.filename} exceeds size limit")

        sha256 = hashlib.sha256(content).hexdigest()
        file_id = FileModel.id.default.arg(None) or ""
        from app.db.models import gen_id
        file_id = gen_id()

        ext = Path(upload_file.filename).suffix
        storage_path = str(upload_dir / f"{file_id}{ext}")

        with open(storage_path, "wb") as f:
            f.write(content)

        mime = _detect_mime(storage_path, upload_file.filename)

        # ZIP files get pending_confirmation status
        initial_status = "pending_confirmation" if "zip" in mime else "uploaded"

        file_record = FileModel(
            id=file_id,
            user_id=user.id,
            conversation_id=conversation_id,
            original_name=upload_file.filename,
            storage_path=storage_path,
            mime_type=mime,
            sha256=sha256,
            size=len(content),
            status=initial_status,
        )
        db.add(file_record)

        audit_logger.log(
            db,
            user_id=user.id,
            conversation_id=conversation_id,
            event_type="file.upload",
            source="web",
            action="upload",
            input_summary=f"file={upload_file.filename}, size={len(content)}, mime={mime}",
        )

        results.append(file_record)

    db.commit()
    for r in results:
        db.refresh(r)
    return results


@router.get("", response_model=list[FileOut])
def list_files(
    conversation_id: str = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(FileModel).filter(FileModel.user_id == user.id)
    if conversation_id:
        q = q.filter(FileModel.conversation_id == conversation_id)
    return q.order_by(FileModel.created_at.desc()).all()


@router.get("/{file_id}", response_model=FileOut)
def get_file(file_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = db.query(FileModel).filter(FileModel.id == file_id, FileModel.user_id == user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    return f


@router.post("/{file_id}/confirm-read", response_model=FileOut)
def confirm_file_read(file_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = db.query(FileModel).filter(FileModel.id == file_id, FileModel.user_id == user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    if f.status == "pending_confirmation":
        f.status = "uploaded"
        db.commit()
        db.refresh(f)
    return f


@router.delete("/{file_id}")
def delete_file(file_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = db.query(FileModel).filter(FileModel.id == file_id, FileModel.user_id == user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    if os.path.exists(f.storage_path):
        os.remove(f.storage_path)
    db.delete(f)
    db.commit()

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="file.delete",
        source="web",
        action="delete",
        input_summary=f"file_id={file_id}, name={f.original_name}",
        risk_level="high",
    )

    return {"detail": "Deleted"}
