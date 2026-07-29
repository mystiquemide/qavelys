from __future__ import annotations

import argparse
import json
from urllib.parse import quote
from urllib.parse import urlsplit

import httpx


def _request_json(client: httpx.Client, url: str) -> dict[str, object]:
    response = client.get(url, headers={"Accept": "application/json"})
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise RuntimeError(f"Expected a JSON object from {url}")
    return payload


def _check_asset(
    client: httpx.Client,
    base_url: str,
    receipt: dict[str, object],
) -> dict[str, object]:
    asset_key = receipt.get("asset_key")
    if not isinstance(asset_key, str) or not asset_key:
        raise RuntimeError("Completed receipt has no asset key")

    response = client.get(f"{base_url}/api/assets/{quote(asset_key, safe='/')}")
    response.raise_for_status()
    body = response.content
    cache_status = response.headers.get("X-Origin-Cache", "")
    run_id = response.headers.get("X-Origin-Run-Id", "")
    digest = response.headers.get("X-Origin-Asset-SHA256", "")

    if cache_status != "HIT":
        raise RuntimeError(f"Expected stored asset HIT, received {cache_status!r}")
    if run_id != receipt.get("run_id"):
        raise RuntimeError("Stored asset run ID does not match the receipt")

    expected_hash = receipt.get("hashes", {})
    if not isinstance(expected_hash, dict) or digest != expected_hash.get("asset_sha256"):
        raise RuntimeError("Stored asset hash does not match the receipt")
    return {"cache": cache_status, "bytes": len(body), "sha256": digest}


def check_run(
    base_url: str,
    run_id: str,
    *,
    check_asset: bool = True,
) -> dict[str, object]:
    clean_base_url = base_url.rstrip("/")
    parsed = urlsplit(clean_base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise RuntimeError("Base URL must be an absolute HTTP or HTTPS URL")

    with httpx.Client(timeout=30, follow_redirects=False) as client:
        receipt = _request_json(
            client,
            f"{clean_base_url}/api/runs/{quote(run_id, safe='')}",
        )
        verification = _request_json(
            client,
            f"{clean_base_url}/api/verify/{quote(run_id, safe='')}",
        )
        asset_result = None
        if check_asset and receipt.get("status") == "completed":
            asset_result = _check_asset(client, clean_base_url, receipt)
    if verification.get("verified") is not True:
        raise RuntimeError(
            f"Run verification failed: {verification.get('checks', {})}"
        )

    result: dict[str, object] = {
        "status": "ok",
        "run_id": run_id,
        "run_status": receipt.get("status", ""),
        "verified": True,
        "checks": verification.get("checks", {}),
    }
    if asset_result is not None:
        result["asset"] = asset_result
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify an existing origin run through its public API."
    )
    parser.add_argument("run_id")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument(
        "--skip-asset",
        action="store_true",
        help="Verify receipt artifacts without downloading the final asset.",
    )
    args = parser.parse_args()

    try:
        result = check_run(
            args.base_url,
            args.run_id,
            check_asset=not args.skip_asset,
        )
    except (httpx.HTTPError, RuntimeError) as exc:
        raise SystemExit(f"integrity check failed: {exc}") from exc
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
