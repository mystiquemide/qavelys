from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, BinaryIO

import boto3
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.config import Settings, get_settings


@dataclass(frozen=True)
class ObjectInfo:
    key: str
    size: int
    content_type: str
    etag: str
    metadata: dict[str, str]


@dataclass(frozen=True)
class StoredObject:
    info: ObjectInfo
    body: bytes
    sha256: str


class B2StorageError(RuntimeError):
    pass


class B2StorageClient:
    def __init__(
        self,
        settings: Settings | None = None,
        client: BaseClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        if not self.settings.b2_configured:
            raise B2StorageError("Backblaze B2 configuration is incomplete")

        self.bucket = self.settings.backblaze_b2_bucket
        self.client = client or boto3.client(
            "s3",
            endpoint_url=self.settings.backblaze_b2_endpoint,
            region_name=self.settings.backblaze_b2_region,
            aws_access_key_id=self.settings.backblaze_b2_key_id,
            aws_secret_access_key=self.settings.backblaze_b2_application_key,
            config=Config(
                signature_version="s3v4",
                retries={"max_attempts": 3, "mode": "standard"},
            ),
        )

    def head_object(self, key: str) -> ObjectInfo | None:
        try:
            response = self.client.head_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            code = exc.response.get("Error", {}).get("Code")
            if status == 404 or code in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise B2StorageError(f"Unable to inspect B2 object {key!r}") from exc
        except BotoCoreError as exc:
            raise B2StorageError(f"Unable to connect to B2 while inspecting {key!r}") from exc
        return self._object_info(key, response)

    def get_object(self, key: str) -> StoredObject | None:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            code = exc.response.get("Error", {}).get("Code")
            if status == 404 or code in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise B2StorageError(f"Unable to read B2 object {key!r}") from exc
        except BotoCoreError as exc:
            raise B2StorageError(f"Unable to connect to B2 while reading {key!r}") from exc

        body = self._read_body(response["Body"])
        info = self._object_info(key, response, fallback_size=len(body))
        return StoredObject(
            info=info,
            body=body,
            sha256=hashlib.sha256(body).hexdigest(),
        )

    def put_object(
        self,
        key: str,
        body: bytes,
        *,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> ObjectInfo:
        clean_metadata = {
            str(name).lower(): str(value)
            for name, value in (metadata or {}).items()
        }
        try:
            response = self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=body,
                ContentType=content_type,
                Metadata=clean_metadata,
            )
        except ClientError as exc:
            raise B2StorageError(f"Unable to write B2 object {key!r}") from exc
        except BotoCoreError as exc:
            raise B2StorageError(f"Unable to connect to B2 while writing {key!r}") from exc

        return ObjectInfo(
            key=key,
            size=len(body),
            content_type=content_type,
            etag=self._clean_etag(response.get("ETag", "")),
            metadata=clean_metadata,
        )

    def list_prefix(self, prefix: str) -> list[str]:
        keys: list[str] = []
        continuation_token: str | None = None

        while True:
            request: dict[str, Any] = {
                "Bucket": self.bucket,
                "Prefix": prefix,
            }
            if continuation_token:
                request["ContinuationToken"] = continuation_token

            try:
                response = self.client.list_objects_v2(**request)
            except ClientError as exc:
                raise B2StorageError(f"Unable to list B2 prefix {prefix!r}") from exc
            except BotoCoreError as exc:
                raise B2StorageError(
                    f"Unable to connect to B2 while listing {prefix!r}"
                ) from exc

            keys.extend(item["Key"] for item in response.get("Contents", []))
            if not response.get("IsTruncated"):
                return keys
            continuation_token = response.get("NextContinuationToken")
            if not continuation_token:
                raise B2StorageError("B2 returned a truncated listing without a continuation token")

    @staticmethod
    def _read_body(body: BinaryIO) -> bytes:
        return body.read()

    @classmethod
    def _object_info(
        cls,
        key: str,
        response: dict[str, Any],
        *,
        fallback_size: int = 0,
    ) -> ObjectInfo:
        return ObjectInfo(
            key=key,
            size=int(response.get("ContentLength", fallback_size)),
            content_type=response.get("ContentType", "application/octet-stream"),
            etag=cls._clean_etag(response.get("ETag", "")),
            metadata={
                str(name).lower(): str(value)
                for name, value in response.get("Metadata", {}).items()
            },
        )

    @staticmethod
    def _clean_etag(value: str) -> str:
        return value.strip('"')
