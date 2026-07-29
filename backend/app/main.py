from __future__ import annotations

import secrets
from collections.abc import Awaitable, Callable
from ipaddress import ip_address
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.requests import Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from app.config import PROJECT_ROOT, get_settings
from app.generation import MediaGenerationError
from app.origin import (
    GenerationRateLimitExceeded,
    InvalidRunId,
    NoMatchingRule,
    OriginResult,
    OriginService,
    RunNotFound,
    StoredAssetNotFound,
    get_origin_service,
)
from app.report import render_report_page
from app.rules import InvalidAssetKey, RuleConfigurationError
from app.storage import B2StorageError


app = FastAPI(
    title="Qavelys",
    summary="A generative media origin backed by Backblaze B2 and Genblaze.",
    version="0.1.0",
    docs_url="/api/docs",
)

FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


@app.middleware("http")
async def add_security_headers(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data: blob:; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "frame-ancestors 'none'; "
        "form-action 'self'; "
        "upgrade-insecure-requests"
    )
    response.headers["Strict-Transport-Security"] = (
        "max-age=31536000; includeSubDomains"
    )
    return response


def _authorize_generation(request: Request) -> str:
    settings = get_settings()
    expected = settings.origin_generation_token
    if not settings.generation_auth_required:
        return _generation_client_id(
            request,
            settings.origin_trusted_client_ip_header,
        )
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Generation authentication is not configured",
        )

    authorization = request.headers.get("Authorization", "")
    scheme, _, supplied = authorization.partition(" ")
    if scheme.lower() != "bearer" or not supplied:
        raise HTTPException(
            status_code=401,
            detail="Generation access code required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not secrets.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=403,
            detail="Generation access code was not accepted",
        )
    return _generation_client_id(
        request,
        settings.origin_trusted_client_ip_header,
    )


def _generation_client_id(request: Request, trusted_header: str) -> str:
    if trusted_header:
        supplied = request.headers.get(trusted_header, "").strip()
        try:
            return str(ip_address(supplied))
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


@app.get("/assets/{key:path}")
def get_asset(
    key: str,
    client_id: str = Depends(_authorize_generation),
    service: OriginService = Depends(get_origin_service),
) -> Response:
    try:
        result = service.resolve(key, client_id=client_id)
    except InvalidAssetKey as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except NoMatchingRule as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuleConfigurationError as exc:
        raise HTTPException(status_code=500, detail="Generation rules are invalid") from exc
    except B2StorageError as exc:
        raise HTTPException(status_code=502, detail="B2 storage request failed") from exc
    except MediaGenerationError as exc:
        raise HTTPException(
            status_code=502,
            detail="Media generation failed",
            headers={
                "X-Origin-Run-Id": exc.run_id,
                "X-Origin-Receipt": f"/api/runs/{exc.run_id}",
            },
        ) from exc
    except GenerationRateLimitExceeded as exc:
        raise HTTPException(
            status_code=429,
            detail=str(exc),
            headers={
                "Retry-After": str(exc.retry_after),
                "X-Origin-Rate-Limit-Scope": exc.scope,
            },
        ) from exc

    return _asset_response(result)


@app.get("/api/assets/{key:path}")
def get_stored_asset(
    key: str,
    service: OriginService = Depends(get_origin_service),
) -> Response:
    """Read a final B2 object without invoking generation on a miss."""
    try:
        result = service.get_stored_asset(key)
    except InvalidAssetKey as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except StoredAssetNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except B2StorageError as exc:
        raise HTTPException(status_code=502, detail="B2 storage request failed") from exc

    response = _asset_response(result)
    response.headers["X-Origin-Read-Only"] = "true"
    return response


def _asset_response(result: OriginResult) -> Response:
    headers = {
        "X-Origin-Cache": result.cache_status,
        "X-Origin-Asset-SHA256": result.asset_sha256,
        "Cache-Control": "no-store",
    }
    if result.run_id:
        headers["X-Origin-Run-Id"] = result.run_id
    if result.provider:
        headers["X-Origin-Provider"] = result.provider
    if result.model:
        headers["X-Origin-Model"] = result.model
    if result.manifest_key:
        headers["X-Origin-Manifest-Key"] = result.manifest_key
    if result.winner_candidate_id:
        headers["X-Origin-Quality-Winner"] = result.winner_candidate_id
        headers["X-Origin-Reject-Count"] = str(result.reject_count)
    if result.receipt_key:
        headers["X-Origin-Receipt"] = f"/api/runs/{result.run_id}"
    return Response(
        content=result.body,
        media_type=result.content_type,
        headers=headers,
    )


@app.get("/api/runs/{run_id}")
def get_run(
    run_id: str,
    service: OriginService = Depends(get_origin_service),
) -> dict[str, object]:
    try:
        return service.get_run(run_id)
    except InvalidRunId as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RunNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except B2StorageError as exc:
        raise HTTPException(status_code=502, detail="B2 storage request failed") from exc


@app.get("/api/runs")
def list_runs(
    limit: int = Query(default=20, ge=1, le=100),
    service: OriginService = Depends(get_origin_service),
) -> dict[str, object]:
    try:
        return service.list_runs(limit)
    except B2StorageError as exc:
        raise HTTPException(status_code=502, detail="B2 storage request failed") from exc


@app.get("/api/verify/{run_id}")
def verify_run(
    run_id: str,
    service: OriginService = Depends(get_origin_service),
) -> dict[str, object]:
    try:
        return service.verify_run(run_id)
    except InvalidRunId as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RunNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except B2StorageError as exc:
        raise HTTPException(status_code=502, detail="B2 storage request failed") from exc


@app.get("/reports/{run_id}", response_class=HTMLResponse)
def report_run(
    run_id: str,
    service: OriginService = Depends(get_origin_service),
) -> HTMLResponse:
    try:
        receipt = service.get_run(run_id)
        verification = service.verify_run(run_id)
    except InvalidRunId as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RunNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except B2StorageError as exc:
        raise HTTPException(status_code=502, detail="B2 storage request failed") from exc

    settings = get_settings()
    return HTMLResponse(
        render_report_page(
            receipt,
            verification,
            public_base_url=settings.origin_public_base_url,
            bucket=settings.backblaze_b2_bucket,
        )
    )


@app.get("/judge/{run_id}", include_in_schema=False)
def legacy_report_route(run_id: str) -> RedirectResponse:
    return RedirectResponse(url=f"/reports/{run_id}", status_code=308)


@app.get("/health")
def health() -> dict[str, object]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": "qavelys",
        "b2": {
            "configured": settings.b2_configured,
            "key_id_present": settings.backblaze_b2_key_id_present,
            "application_key_present": settings.backblaze_b2_application_key_present,
        },
        "genblaze": {
            "configured": settings.genblaze_configured,
            "nvidia_api_key_present": settings.nvidia_api_key_present,
        },
        "groq": {
            "configured": settings.groq_configured,
            "api_key_present": settings.groq_api_key_present,
            "prompt_refinement_enabled": settings.groq_prompt_refinement_enabled,
            "prompt_refinement_configured": settings.groq_prompt_refinement_configured,
        },
        "origin": {
            "max_generations_per_minute": settings.origin_max_generations_per_minute,
            "max_generations_per_client_per_hour": (
                settings.origin_max_generations_per_client_per_hour
            ),
            "max_generations_per_day": settings.origin_max_generations_per_day,
            "generation_auth_required": settings.generation_auth_required,
            "generation_auth_configured": settings.generation_auth_configured,
            "trusted_client_ip_header_configured": bool(
                settings.origin_trusted_client_ip_header
            ),
        },
    }


@app.get("/{frontend_path:path}", include_in_schema=False)
def frontend_app(request: Request, frontend_path: str) -> Response:
    """Serve the production SPA while leaving API routes to FastAPI."""
    reserved_prefixes = (
        "api/",
        "assets/",
        "reports/",
        "judge/",
        "health",
        "openapi.json",
    )
    if frontend_path.startswith(reserved_prefixes):
        raise HTTPException(status_code=404, detail="API route not found")

    index = FRONTEND_DIST / "index.html"
    if not index.is_file():
        raise HTTPException(status_code=404, detail="Frontend build is not installed")

    requested = (FRONTEND_DIST / frontend_path).resolve()
    try:
        requested.relative_to(FRONTEND_DIST.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Frontend asset not found") from exc

    if frontend_path and requested.is_file():
        return FileResponse(requested)
    if frontend_path and Path(frontend_path).suffix:
        raise HTTPException(status_code=404, detail="Frontend asset not found")
    public_origin = str(request.base_url).rstrip("/")
    html = index.read_text(encoding="utf-8").replace(
        "__QAVELYS_ORIGIN__",
        public_origin,
    )
    return HTMLResponse(html)
