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
    if not first.headers.get("x-origin-quality-winner"):
        raise RuntimeError("First origin response has no quality-gate winner")
    if int(first.headers.get("x-origin-reject-count", "0")) < 1:
        raise RuntimeError("First origin response has no rejected candidate")

    second = client.get(f"/assets/{key}")
    if second.status_code != 200:
        raise RuntimeError(f"Second origin request failed with status {second.status_code}")
    if second.headers.get("x-origin-cache") != "HIT":
        raise RuntimeError("Second origin response was not HIT")
    if first.content != second.content:
        raise RuntimeError("Stored B2 response differs from generated response")
    if first.headers.get("x-origin-run-id") != second.headers.get("x-origin-run-id"):
        raise RuntimeError("Stored B2 run metadata differs from generated response")
    if first.headers.get("x-origin-quality-winner") != second.headers.get(
        "x-origin-quality-winner"
    ):
        raise RuntimeError("Stored B2 quality metadata differs from generated response")
    if first.headers.get("x-origin-asset-sha256") != second.headers.get(
        "x-origin-asset-sha256"
    ):
        raise RuntimeError("Stored B2 hash metadata differs from generated response")

    receipt_path = first.headers.get("x-origin-receipt")
    if not receipt_path:
        raise RuntimeError("Origin response has no receipt path")
    receipt = client.get(receipt_path)
    if receipt.status_code != 200:
        raise RuntimeError(f"Run receipt failed with status {receipt.status_code}")
    verification = client.get(f"/api/verify/{first.headers['x-origin-run-id']}")
    if verification.status_code != 200:
        raise RuntimeError(
            f"Run verification failed with status {verification.status_code}"
        )
    if verification.json().get("verified") is not True:
        raise RuntimeError("Run verification checks did not pass")

    print(
        {
            "status": "ok",
            "key": key,
            "first": first.headers["x-origin-cache"],
            "second": second.headers["x-origin-cache"],
            "run_id": first.headers["x-origin-run-id"],
            "winner": first.headers["x-origin-quality-winner"],
            "reject_count": int(first.headers["x-origin-reject-count"]),
            "receipt": receipt_path,
            "verified": verification.json()["verified"],
            "bytes": len(first.content),
            "sha256": first.headers["x-origin-asset-sha256"],
        }
    )


if __name__ == "__main__":
    main()
