"""Private local file storage for development and small self-hosted deployments."""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote

import httpx

from knowledge_agent.core.config import get_settings


class LocalStorage:
    def __init__(self, root: Path | None = None) -> None:
        configured_root = root or get_settings().storage_root
        self.root = configured_root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Storage key escapes the configured storage directory.")
        return path

    def save(self, key: str, data: bytes) -> None:
        destination = self._path(key)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=destination.parent, delete=False) as temporary:
            temporary.write(data)
            temp_path = Path(temporary.name)
        os.replace(temp_path, destination)

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        path = self._path(key)
        if path.exists():
            path.unlink()


class SupabaseStorage:
    """Private Supabase Storage adapter. Keep the service role key on the API only."""

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise RuntimeError(
                "Supabase URL and service role key are required for Supabase storage."
            )
        self.base_url = settings.supabase_url.rstrip("/")
        self.bucket = settings.supabase_storage_bucket
        self.key = settings.supabase_service_role_key

    def _url(self, key: str) -> str:
        path = "/".join(quote(part, safe="") for part in key.split("/"))
        bucket = quote(self.bucket, safe="")
        return f"{self.base_url}/storage/v1/object/{bucket}/{path}"

    def _headers(self) -> dict[str, str]:
        return {"apikey": self.key, "Authorization": f"Bearer {self.key}"}

    def save(self, key: str, data: bytes) -> None:
        content_type = {
            ".pdf": "application/pdf",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }.get(Path(key).suffix.lower(), "application/octet-stream")
        headers = {**self._headers(), "Content-Type": content_type}
        response = httpx.post(self._url(key), content=data, headers=headers, timeout=60)
        response.raise_for_status()

    def read(self, key: str) -> bytes:
        response = httpx.get(self._url(key), headers=self._headers(), timeout=60)
        response.raise_for_status()
        return response.content

    def delete(self, key: str) -> None:
        response = httpx.delete(self._url(key), headers=self._headers(), timeout=60)
        response.raise_for_status()


def get_storage() -> LocalStorage | SupabaseStorage:
    if get_settings().storage_backend == "supabase":
        return SupabaseStorage()
    return LocalStorage()
