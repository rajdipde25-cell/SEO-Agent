"""Evidence storage: persists the raw artifacts that back every Issue so that
reports are independently auditable (HTML snapshot, rendered DOM, screenshots,
HTTP headers, Lighthouse JSON, network waterfall, schema JSON, axe results).

Pluggable backend: "local" (filesystem, default) or "s3" (any S3-compatible
endpoint incl. MinIO/R2). The engine calls `EvidenceStore.save_*` helpers;
it never writes files directly. Absence of S3 config silently uses local.

Storage layout (backend-agnostic key):
    scans/<scan_id>/<artifact_type>/<sha1-of-url-or-uuid>.<ext>
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.core.config import Settings, get_settings
from app.core.enums import ArtifactType

logger = logging.getLogger(__name__)

_EXT_BY_TYPE: dict[ArtifactType, str] = {
    ArtifactType.HTML_SNAPSHOT: "html",
    ArtifactType.SCREENSHOT: "png",
    ArtifactType.LIGHTHOUSE_JSON: "json",
    ArtifactType.NETWORK_WATERFALL: "json",
    ArtifactType.HTTP_HEADERS: "json",
    ArtifactType.SCHEMA_JSON: "json",
    ArtifactType.AXE_RESULTS: "json",
    ArtifactType.OTHER: "bin",
}

_CONTENT_TYPE_BY_TYPE: dict[ArtifactType, str] = {
    ArtifactType.HTML_SNAPSHOT: "text/html",
    ArtifactType.SCREENSHOT: "image/png",
    ArtifactType.LIGHTHOUSE_JSON: "application/json",
    ArtifactType.NETWORK_WATERFALL: "application/json",
    ArtifactType.HTTP_HEADERS: "application/json",
    ArtifactType.SCHEMA_JSON: "application/json",
    ArtifactType.AXE_RESULTS: "application/json",
    ArtifactType.OTHER: "application/octet-stream",
}


@dataclass
class StoredArtifact:
    """Return value of a save operation — everything needed to create an
    EvidenceArtifact ORM row (done by the engine, not here, to keep this module
    free of DB coupling).
    """

    artifact_type: ArtifactType
    storage_path: str  # backend-qualified: "local:<abs>" or "s3://bucket/key"
    content_type: str
    size_bytes: int
    page_url: str | None = None


class StorageBackend:
    def write(self, key: str, data: bytes) -> str:  # returns storage_path
        raise NotImplementedError

    def read(self, storage_path: str) -> bytes:
        raise NotImplementedError


class LocalStorageBackend(StorageBackend):
    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, key: str, data: bytes) -> str:
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return f"local:{path}"

    def read(self, storage_path: str) -> bytes:
        raw = storage_path.removeprefix("local:")
        return Path(raw).read_bytes()


class S3StorageBackend(StorageBackend):
    """Lazy-imports boto3 so the dependency is only needed when S3 is selected.
    Any S3-compatible endpoint works via endpoint_url (MinIO, Cloudflare R2...).
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._bucket = settings.evidence_s3_bucket
        self._client = None

    def _get_client(self):
        if self._client is None:
            import boto3  # type: ignore

            self._client = boto3.client(
                "s3",
                endpoint_url=self._settings.evidence_s3_endpoint_url,
                aws_access_key_id=self._settings.evidence_s3_access_key,
                aws_secret_access_key=self._settings.evidence_s3_secret_key,
            )
        return self._client

    def write(self, key: str, data: bytes) -> str:
        self._get_client().put_object(Bucket=self._bucket, Key=key, Body=data)
        return f"s3://{self._bucket}/{key}"

    def read(self, storage_path: str) -> bytes:
        _, _, rest = storage_path.partition("s3://")
        bucket, _, key = rest.partition("/")
        obj = self._get_client().get_object(Bucket=bucket, Key=key)
        return obj["Body"].read()


def _build_backend(settings: Settings) -> StorageBackend:
    if settings.evidence_storage_backend.lower() == "s3" and settings.evidence_s3_bucket:
        try:
            return S3StorageBackend(settings)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("S3 evidence backend unavailable (%s); using local.", exc)
    return LocalStorageBackend(settings.evidence_local_path)


class EvidenceStore:
    """High-level API used by the engine. One instance per scan run is fine."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._backend = _build_backend(self._settings)

    def _key(self, scan_id: str, artifact_type: ArtifactType, discriminator: str) -> str:
        h = hashlib.sha1(discriminator.encode("utf-8")).hexdigest()[:16]
        ext = _EXT_BY_TYPE.get(artifact_type, "bin")
        return f"scans/{scan_id}/{artifact_type.value}/{h}.{ext}"

    def save_bytes(
        self,
        scan_id: str,
        artifact_type: ArtifactType,
        data: bytes,
        *,
        page_url: str | None = None,
        discriminator: str | None = None,
    ) -> StoredArtifact:
        disc = discriminator or page_url or uuid.uuid4().hex
        key = self._key(scan_id, artifact_type, disc)
        storage_path = self._backend.write(key, data)
        return StoredArtifact(
            artifact_type=artifact_type,
            storage_path=storage_path,
            content_type=_CONTENT_TYPE_BY_TYPE.get(artifact_type, "application/octet-stream"),
            size_bytes=len(data),
            page_url=page_url,
        )

    def save_text(
        self,
        scan_id: str,
        artifact_type: ArtifactType,
        text: str,
        *,
        page_url: str | None = None,
        discriminator: str | None = None,
    ) -> StoredArtifact:
        return self.save_bytes(
            scan_id, artifact_type, text.encode("utf-8"),
            page_url=page_url, discriminator=discriminator,
        )

    def save_json(
        self,
        scan_id: str,
        artifact_type: ArtifactType,
        obj: object,
        *,
        page_url: str | None = None,
        discriminator: str | None = None,
    ) -> StoredArtifact:
        data = json.dumps(obj, default=str, ensure_ascii=False, indent=2).encode("utf-8")
        return self.save_bytes(
            scan_id, artifact_type, data,
            page_url=page_url, discriminator=discriminator,
        )

    def read(self, storage_path: str) -> bytes:
        return self._backend.read(storage_path)
