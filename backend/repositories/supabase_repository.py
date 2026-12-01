"""Supabase-only persistence. Requests carry the caller JWT; RLS remains authoritative."""

import hashlib
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import UUID, uuid4

import httpx


class CloudError(Exception):
    def __init__(self, code, status=503):
        self.code, self.status = code, status
        super().__init__(code)


@dataclass(frozen=True)
class Config:
    url: str
    public_key: str

    @classmethod
    def environment(cls):
        url = os.getenv("SUPABASE_URL", "").rstrip("/")
        key = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
        parsed = urlparse(url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.query
            or parsed.fragment
            or parsed.path not in ("", "/")
            or not key
            or key.startswith("sb_secret_")
        ):
            raise CloudError("SUPABASE_NOT_CONFIGURED")
        expected = os.getenv("SUPABASE_EXPECTED_PROJECT_REF", "")
        if expected and parsed.hostname != expected + ".supabase.co":
            raise CloudError("SUPABASE_PROJECT_MISMATCH")
        return cls(url, key)


async def checked(client, method, url, **kwargs):
    try:
        response = await client.request(method, url, **kwargs)
    except httpx.RequestError:
        raise CloudError("SUPABASE_CONNECTION_FAILED") from None
    if response.status_code >= 400:
        # Never surface provider bodies, credentials, private paths or SQL details.
        if response.status_code == 429:
            raise CloudError("SUPABASE_RATE_LIMIT", 429)
        if response.status_code in (402, 507):
            raise CloudError("SUPABASE_QUOTA", 507)
        if response.status_code in (401, 403):
            raise CloudError("SUPABASE_ACCESS_DENIED", response.status_code)
        if response.status_code == 404:
            raise CloudError("SUPABASE_NOT_FOUND", 404)
        try:
            body = response.json()
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        if (
            body.get("code") == "P0001"
            and "quota" in str(body.get("message", "")).lower()
        ):
            raise CloudError("SUPABASE_QUOTA", 429)
        if not isinstance(body, dict):
            body = {}
        if body.get("code") == "P0002":
            raise CloudError("OBSERVATION_NOT_FOUND", 404)
        raise CloudError("SUPABASE_OPERATION_FAILED")
    return response


@dataclass
class Principal:
    user_id: str
    token: str


class AuthService:
    def __init__(self, config, client):
        self.config, self.client = config, client
        self.cache = {}  # bounded transient cache of already provider-validated tokens, <=5 seconds

    async def verify(self, token, force=False):
        if not token or len(token) > 8192:
            raise CloudError("AUTH_REQUIRED", 401)
        fingerprint = hashlib.sha256(token.encode()).hexdigest()
        now = time.monotonic()
        cached = self.cache.get(fingerprint)
        if not force and cached and now - cached[1] < 5:
            return Principal(cached[0], token)
        try:
            response = await checked(
                self.client,
                "GET",
                self.config.url + "/auth/v1/user",
                headers={
                    "apikey": self.config.public_key,
                    "Authorization": "Bearer " + token,
                },
            )
        except CloudError as error:
            # Auth's user endpoint may reject an expired JWT with 403. Normalize only
            # this identity check to 401 so clients refresh; keep database/RLS 403s intact.
            if error.status in (401, 403):
                self.cache.pop(fingerprint, None)
                raise CloudError("AUTH_INVALID", 401) from None
            raise
        user = response.json()
        try:
            uid = str(UUID(user["id"]))
            if user.get("role") != "authenticated":
                raise ValueError()
        except (KeyError, ValueError, TypeError):
            raise CloudError("AUTH_INVALID", 401)
        if len(self.cache) >= 128:
            self.cache.clear()
        self.cache[fingerprint] = (uid, now)
        return Principal(uid, token)

    async def token(self, grant, body):
        try:
            response = await self.client.post(
                self.config.url + "/auth/v1/token",
                params={"grant_type": grant},
                headers={"apikey": self.config.public_key},
                json=body,
            )
        except httpx.RequestError:
            raise CloudError("SUPABASE_CONNECTION_FAILED") from None
        if response.status_code in (400, 401):
            raise CloudError("AUTH_CREDENTIALS_REJECTED", 401)
        # Reuse the common response mapping without repeating a token grant request.
        if response.status_code >= 400:
            raise CloudError(
                "SUPABASE_RATE_LIMIT"
                if response.status_code == 429
                else "SUPABASE_AUTH_UNAVAILABLE",
                429 if response.status_code == 429 else 503,
            )
        data = response.json()
        return {
            key: data[key]
            for key in ("access_token", "refresh_token", "expires_in", "token_type")
        }


class SupabaseRepository:
    def __init__(self, config, client, principal):
        self.config, self.client, self.principal = config, client, principal
        self.headers = {
            "apikey": config.public_key,
            "Authorization": "Bearer " + principal.token,
        }

    async def rpc(self, name, payload):
        result = await checked(
            self.client,
            "POST",
            self.config.url + "/rest/v1/rpc/" + name,
            headers=self.headers,
            json=payload,
        )
        return result.json() if result.content else None

    async def start_session(self, platform="web", name="Default camera"):
        return await self.rpc(
            "start_camera_session", {"p_name": name, "p_platform": platform}
        )

    async def end_session(self, session_id):
        await self.rpc("end_camera_session", {"p_session": session_id})

    async def save(
        self,
        image,
        text,
        objects,
        sharpness,
        session_id,
        processing=None,
        captured_at=None,
    ):
        if not image or len(image) > 150000:
            raise CloudError("SELECTED_IMAGE_SIZE_LIMIT", 413)
        # Equal images in different camera sessions are separate visual events.
        digest = hashlib.sha256(str(session_id).encode() + b"\0" + image).hexdigest()
        processing = {
            **(processing or {}),
            "hash_scope": "camera_session",
            "image_sha256": hashlib.sha256(image).hexdigest(),
        }
        key = str(uuid4())
        intent = await self.rpc(
            "reserve_observation",
            {
                "p_id": key,
                "p_session": session_id,
                "p_hash": digest,
                "p_size": len(image),
                "p_timestamp": captured_at or datetime.now(timezone.utc).isoformat(),
                "p_sharpness": sharpness,
            },
        )
        if not intent["created"]:
            return {
                "id": intent["id"],
                "saved": False,
                "duplicate": True,
                "status": intent["status"],
            }
        # The durable pending intent is intentionally kept on every failure, including an
        # ambiguous upload timeout. Cleanup can remove bytes even if this process crashes.
        expected = self.principal.user_id + "/" + key + ".jpg"
        if intent["image_path"] != expected:
            raise CloudError("INVALID_STORAGE_PATH")
        upload_start = time.perf_counter()
        await checked(
            self.client,
            "POST",
            self.config.url + "/storage/v1/object/observations/" + expected,
            headers={**self.headers, "Content-Type": "image/jpeg", "x-upsert": "false"},
            content=image,
        )
        upload_ms = round((time.perf_counter() - upload_start) * 1000, 2)
        context = (processing or {}).get("native_context") or {}
        info = (
            "Concurrent native labels (not exact image alignment): "
            + ", ".join(o["label"] for o in context.get("objects", []))
            if context
            else ""
        )
        await self.rpc(
            "finalize_observation",
            {
                "p_id": key,
                "p_text": text[:12000],
                "p_info": info[:2000],
                "p_processing": processing or {},
                "p_objects": objects[:50],
            },
        )
        return {
            "id": key,
            "saved": True,
            "duplicate": False,
            "status": "ready",
            "upload_ms": upload_ms,
        }

    async def search(self, query="", since=None, until=None, label="", limit=50):
        return await self.rpc(
            "search_observations",
            {
                "p_query": query,
                "p_since": since,
                "p_until": until,
                "p_label": label,
                "p_limit": min(limit, 50),
            },
        )

    async def storage_summary(self):
        # Exact owner/RLS-scoped ready, unexpired count; never replace an unknown count with zero.
        response = await checked(
            self.client,
            "GET",
            self.config.url + "/rest/v1/observations",
            headers={**self.headers, "Prefer": "count=exact"},
            params={
                "select": "id",
                "user_id": "eq." + self.principal.user_id,
                "status": "eq.ready",
                "expires_at": "gt." + datetime.now(timezone.utc).isoformat(),
                "limit": 1,
            },
        )
        count = response.headers.get("content-range", "").rsplit("/", 1)[-1]
        return int(count) if count.isdigit() else None

    async def sessions(self):
        response = await checked(
            self.client,
            "GET",
            self.config.url + "/rest/v1/camera_sessions",
            headers=self.headers,
            params={
                "user_id": "eq." + self.principal.user_id,
                "select": "id,started_at,ended_at",
                "order": "started_at.desc",
                "limit": 50,
            },
        )
        return response.json()

    async def session_evidence(
        self, session_id, since=None, until=None, query="", limit=3, vectors=False
    ):
        select = "id,session_id,timestamp,text,info,processing,objects:detected_objects(label,box,confidence,distance_m,distance_status)"
        if vectors:
            select += ",embedding,embedding_model"
        params = [
            ("session_id", "eq." + str(UUID(str(session_id)))),
            ("user_id", "eq." + self.principal.user_id),
            ("status", "eq.ready"),
            ("select", select),
            ("order", "timestamp.desc"),
            ("limit", min(50, limit)),
        ]
        if since:
            params.append(("timestamp", "gte." + since))
        if until:
            params.append(("timestamp", "lte." + until))
        if query:
            params.append(("search_document", "wfts(simple)." + query))
        result = await checked(
            self.client,
            "GET",
            self.config.url + "/rest/v1/observations",
            headers=self.headers,
            params=params,
        )
        return result.json()

    async def embed_observation(self, key, vector, model):
        return await self.rpc(
            "set_observation_embedding",
            {"p_id": key, "p_embedding": vector, "p_model": model},
        )

    async def semantic_search(
        self, vector, model, query="", since=None, until=None, label="", limit=50
    ):
        return await self.rpc(
            "search_observations_semantic",
            {
                "p_embedding": vector,
                "p_model": model,
                "p_query": query,
                "p_since": since,
                "p_until": until,
                "p_label": label,
                "p_limit": min(limit, 50),
            },
        )

    async def image(self, key):
        # Caller-supplied paths are never accepted; private Storage applies its own RLS.
        path = self.principal.user_id + "/" + str(UUID(str(key))) + ".jpg"
        response = await checked(
            self.client,
            "GET",
            self.config.url + "/storage/v1/object/authenticated/observations/" + path,
            headers=self.headers,
        )
        return response.content

    async def delete(self, key):
        await self.rpc("queue_observation_delete", {"p_id": str(key)})

    async def question(self, question, answer, language, evidence, provider):
        return await self.rpc(
            "record_question",
            {
                "p_question": question,
                "p_answer": answer[:4000],
                "p_language": language,
                "p_provider": provider,
                "p_evidence": evidence,
            },
        )

    async def history(self):
        response = await checked(
            self.client,
            "GET",
            self.config.url + "/rest/v1/questions",
            headers=self.headers,
            params={
                "select": "*,evidence:answer_evidence(observation_id)",
                "order": "timestamp.desc",
                "limit": 50,
            },
        )
        return response.json()
