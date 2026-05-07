from pathlib import Path


class FileParser:
    def detect_mime(self, file_path: str, filename: str) -> str:
        try:
            import magic
            return magic.from_file(file_path, mime=True)
        except Exception:
            return self._detect_by_extension(filename)

    def _detect_by_extension(self, filename: str) -> str:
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
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".tif": "image/tiff",
            ".tiff": "image/tiff",
            ".eml": "message/rfc822",
            ".msg": "application/vnd.ms-outlook",
            ".zip": "application/zip",
        }
        return mime_map.get(ext, "application/octet-stream")

    def is_allowed_mime(self, mime_type: str) -> bool:
        allowed_prefixes = [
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
        ]
        return any(mime_type.startswith(prefix) for prefix in allowed_prefixes)


file_parser = FileParser()
