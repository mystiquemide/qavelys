from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def main() -> None:
    key = f"demo/task5-{uuid4().hex}.png"
    client = TestClient(app)

    first = client.get(f"/assets/{key}")
    if first.status_code != 200:
        raise RuntimeError(f"First origin request failed with status {first.status_code}")
    if first.headers.get("x-origin-cache") != "MISS-GENERATED":
        raise RuntimeError("First origin response was not MISS-GENERATED")

    second = client.get(f"/assets/{key}")
    if second.status_code != 200:
        raise RuntimeError(f"Second origin request failed with status {second.status_code}")
    if second.headers.get("x-origin-cache") != "HIT":
        raise RuntimeError("Second origin response was not HIT")
    if first.content != second.content:
        raise RuntimeError("Stored B2 response differs from generated response")
    if first.headers.get("x-origin-run-id") != second.headers.get("x-origin-run-id"):
        raise RuntimeError("Stored B2 run metadata differs from generated response")
    if first.headers.get("x-origin-asset-sha256") != second.headers.get(
        "x-origin-asset-sha256"
    ):
        raise RuntimeError("Stored B2 hash metadata differs from generated response")

    print(
        {
            "status": "ok",
            "key": key,
            "first": first.headers["x-origin-cache"],
            "second": second.headers["x-origin-cache"],
            "run_id": first.headers["x-origin-run-id"],
            "bytes": len(first.content),
            "sha256": first.headers["x-origin-asset-sha256"],
        }
    )


if __name__ == "__main__":
    main()
