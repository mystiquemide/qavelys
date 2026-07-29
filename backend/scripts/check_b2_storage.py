from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from uuid import uuid4

from app.storage import B2StorageClient


def main() -> None:
    storage = B2StorageClient()
    body = f"B2 storage check at {datetime.now(UTC).isoformat()}".encode()
    digest = hashlib.sha256(body).hexdigest()
    key = f"_checks/storage/{uuid4().hex}.txt"
    metadata = {
        "sha256": digest,
        "check": "b2-storage",
    }

    written = storage.put_object(
        key,
        body,
        content_type="text/plain",
        metadata=metadata,
    )
    inspected = storage.head_object(key)
    loaded = storage.get_object(key)
    listed = storage.list_prefix("_checks/storage/")

    if inspected is None or loaded is None:
        raise RuntimeError("Live B2 fixture was not readable after upload")
    if loaded.sha256 != digest:
        raise RuntimeError("Live B2 fixture hash did not match")
    if inspected.metadata != metadata:
        raise RuntimeError("Live B2 fixture metadata did not match")
    if key not in listed:
        raise RuntimeError("Live B2 fixture was missing from prefix listing")

    print(
        {
            "status": "ok",
            "key": key,
            "bytes": written.size,
            "sha256": digest,
            "metadata_verified": True,
            "prefix_listing_verified": True,
        }
    )


if __name__ == "__main__":
    main()
