from __future__ import annotations

import hashlib
from io import BytesIO

import boto3
from botocore.config import Config
from botocore.response import StreamingBody
from botocore.stub import Stubber

from app.config import Settings
from app.storage import B2StorageClient


def test_storage_round_trip_contract() -> None:
    body = b"b2-storage-fixture"
    digest = hashlib.sha256(body).hexdigest()
    key = "_checks/storage/fixture.txt"
    metadata = {"sha256": digest, "check": "b2-storage"}
    settings = _settings()
    s3 = boto3.client(
        "s3",
        endpoint_url=settings.backblaze_b2_endpoint,
        region_name=settings.backblaze_b2_region,
        aws_access_key_id=settings.backblaze_b2_key_id,
        aws_secret_access_key=settings.backblaze_b2_application_key,
        config=Config(signature_version="s3v4"),
    )

    with Stubber(s3) as stubber:
        stubber.add_response(
            "put_object",
            {"ETag": f'"{digest}"'},
            {
                "Bucket": settings.backblaze_b2_bucket,
                "Key": key,
                "Body": body,
                "ContentType": "text/plain",
                "Metadata": metadata,
            },
        )
        stubber.add_response(
            "head_object",
            {
                "ContentLength": len(body),
                "ContentType": "text/plain",
                "ETag": f'"{digest}"',
                "Metadata": metadata,
            },
            {"Bucket": settings.backblaze_b2_bucket, "Key": key},
        )
        stubber.add_response(
            "get_object",
            {
                "Body": StreamingBody(BytesIO(body), len(body)),
                "ContentLength": len(body),
                "ContentType": "text/plain",
                "ETag": f'"{digest}"',
                "Metadata": metadata,
            },
            {"Bucket": settings.backblaze_b2_bucket, "Key": key},
        )
        stubber.add_response(
            "list_objects_v2",
            {
                "IsTruncated": False,
                "Contents": [{"Key": key, "Size": len(body)}],
                "Name": settings.backblaze_b2_bucket,
                "Prefix": "_checks/storage/",
                "KeyCount": 1,
                "MaxKeys": 1000,
            },
            {
                "Bucket": settings.backblaze_b2_bucket,
                "Prefix": "_checks/storage/",
            },
        )

        storage = B2StorageClient(settings=settings, client=s3)
        written = storage.put_object(
            key,
            body,
            content_type="text/plain",
            metadata=metadata,
        )
        inspected = storage.head_object(key)
        loaded = storage.get_object(key)
        keys = storage.list_prefix("_checks/storage/")

    assert written.etag == digest
    assert inspected is not None
    assert inspected.metadata == metadata
    assert loaded is not None
    assert loaded.body == body
    assert loaded.sha256 == digest
    assert key in keys


def _settings() -> Settings:
    return Settings(
        backblaze_b2_endpoint="https://s3.example.test",
        backblaze_b2_region="test-region",
        backblaze_b2_bucket="test-bucket",
        backblaze_b2_key_id="test-key-id",
        backblaze_b2_application_key="test-application-key",
        origin_public_base_url="http://localhost:8000",
        origin_allowed_prefixes=("demo/",),
        origin_rules_path="./rules.json",
        origin_max_generations_per_minute=10,
        origin_max_generations_per_client_per_hour=3,
        origin_max_generations_per_day=25,
        origin_require_generation_auth=True,
        origin_trusted_client_ip_header="",
        origin_generation_token="test-generation-token",
        genblaze_provider_mode="live",
        genblaze_default_image_provider="nvidia",
        genblaze_image_model="black-forest-labs/flux.2-klein-4b",
        genblaze_timeout_seconds=300,
        nvidia_api_key="test-nvidia-key",
        groq_api_key="test-groq-key",
        groq_model="test-model",
        groq_prompt_refinement_enabled=True,
        groq_timeout_seconds=10,
        quality_gate_enable_model_check=False,
        quality_gate_min_width=1024,
        quality_gate_min_height=576,
        quality_gate_max_bytes=5_000_000,
    )
