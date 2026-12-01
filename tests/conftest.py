"""In-memory provider CONTRACT MOCK. Does not execute Supabase/PostgreSQL or prove RLS."""

import json
from datetime import datetime, timezone
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

import backend.app as application
from backend.core import lifespan as lifespan_module
from backend.runtime import user_state as runtime

USER_A = "11111111-1111-4111-8111-111111111111"
USER_B = "22222222-2222-4222-8222-222222222222"
HEADERS = {"Authorization": "Bearer user-a"}


def application_routes(router):
    for route in router.routes:
        included = getattr(route, "original_router", None)
        if included is None:
            yield route
        else:
            yield from application_routes(included)


class CloudMock:
    def __init__(self):
        self.rows = {}
        self.images = {}
        self.sessions = {}
        self.ended_sessions = set()
        self.questions = []
        self.jobs = {}
        self.requests = []
        self.failures = {}

    def fail(self, operation, status=503, count=1):
        self.failures[operation] = [status, count]

    def handle(self, request):
        path = request.url.path
        self.requests.append((request.method, path, dict(request.headers)))
        operation = path.rsplit("/", 1)[-1]
        if "/storage/v1/" in path:
            operation = "storage-" + request.method
        if operation in self.failures and self.failures[operation][1] > 0:
            self.failures[operation][1] -= 1
            return httpx.Response(
                self.failures[operation][0], json={"message": "provider failure"}
            )
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        owner = {"user-a": USER_A, "user-b": USER_B}.get(token)
        if path == "/auth/v1/token":
            body = json.loads(request.content)
            valid = (
                body.get("password") == "valid-password"
                or body.get("refresh_token") == "refresh-a"
            )
            return httpx.Response(
                200 if valid else 400,
                json={
                    "access_token": "user-a",
                    "refresh_token": "refresh-a",
                    "expires_in": 3600,
                    "token_type": "bearer",
                }
                if valid
                else {},
            )
        if path == "/auth/v1/user":
            return httpx.Response(
                200 if owner else 401,
                json={"id": owner, "role": "authenticated"} if owner else {},
            )
        if path == "/auth/v1/logout":
            return httpx.Response(204)
        admin = (
            request.headers.get("apikey") == "sb_secret_test_key"
            and "authorization" not in request.headers
        )
        if not owner and not admin:
            return httpx.Response(401, json={})
        body = (
            json.loads(request.content)
            if request.headers.get("content-type", "").startswith("application/json")
            and request.content
            else {}
        )
        if operation == "start_camera_session":
            key = str(uuid4())
            self.sessions[key] = owner
            return httpx.Response(200, json=key)
        if operation == "end_camera_session":
            if self.sessions.get(body["p_session"]) == owner:
                self.ended_sessions.add(body["p_session"])
            return httpx.Response(
                204 if self.sessions.get(body["p_session"]) == owner else 403
            )
        if operation == "reserve_observation":
            if self.sessions.get(body["p_session"]) != owner:
                return httpx.Response(403, json={})
            for row in self.rows.values():
                if row["user_id"] == owner and row["content_hash"] == body["p_hash"]:
                    return httpx.Response(
                        200,
                        json={
                            "id": row["id"],
                            "status": row["status"],
                            "created": False,
                        },
                    )
            key = body["p_id"]
            row = {
                "id": key,
                "user_id": owner,
                "session_id": body["p_session"],
                "status": "pending",
                "content_hash": body["p_hash"],
                "image_path": owner + "/" + key + ".jpg",
                "timestamp": body["p_timestamp"],
                "sharpness": body["p_sharpness"],
            }
            self.rows[key] = row
            return httpx.Response(200, json={**row, "created": True})
        if operation == "finalize_observation":
            row = self.rows.get(body["p_id"])
            if (
                not row
                or row["user_id"] != owner
                or row["image_path"] not in self.images
            ):
                return httpx.Response(403, json={})
            row.update(
                status="ready",
                text=body["p_text"],
                info=body["p_info"],
                processing=body["p_processing"],
                objects=body["p_objects"],
            )
            return httpx.Response(204)
        if operation == "search_observations":
            rows = [
                row
                for row in self.rows.values()
                if row["user_id"] == owner and row["status"] == "ready"
            ]
            query = body["p_query"].lower()
            rows = [
                r
                for r in rows
                if not query
                or query in (r["text"] + r["info"] + str(r["objects"])).lower()
            ]
            if body["p_since"]:
                rows = [r for r in rows if r["timestamp"] >= body["p_since"]]
            if body["p_until"]:
                rows = [r for r in rows if r["timestamp"] <= body["p_until"]]
            if body["p_label"]:
                rows = [
                    r
                    for r in rows
                    if any(o["label"] == body["p_label"] for o in r["objects"])
                ]
            return httpx.Response(200, json=rows[: body["p_limit"]])
        if operation == "record_question":
            if any(
                self.rows.get(i, {}).get("user_id") != owner for i in body["p_evidence"]
            ):
                return httpx.Response(403, json={})
            key = str(uuid4())
            self.questions.append(
                {
                    "id": key,
                    "user_id": owner,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "question": body["p_question"],
                    "answer": body["p_answer"],
                    "language": body["p_language"],
                    "evidence": body["p_evidence"],
                }
            )
            return httpx.Response(200, json=key)
        if path == "/rest/v1/observations":
            q = request.url.params
            rows = [
                r
                for r in self.rows.values()
                if r["user_id"] == owner
                and r["status"] == "ready"
                and not r.get("expired")
            ]
            sid = q.get("session_id", "").removeprefix("eq.")
            if sid:
                rows = [r for r in rows if r.get("session_id") == sid]
            for value in q.get_list("timestamp"):
                rows = [
                    r
                    for r in rows
                    if (
                        r["timestamp"] >= value[4:]
                        if value.startswith("gte.")
                        else r["timestamp"] <= value[4:]
                    )
                ]
            term = q.get("search_document", "").removeprefix("wfts(simple).")
            if term:
                rows = [
                    r
                    for r in rows
                    if term.lower()
                    in (r.get("text", "") + str(r.get("objects", []))).lower()
                ]
            return httpx.Response(
                200,
                json=sorted(rows, key=lambda r: r["timestamp"], reverse=True)[
                    : int(q.get("limit", "50"))
                ],
            )
        if path == "/rest/v1/camera_sessions":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": sid,
                        "started_at": datetime.now(timezone.utc).isoformat(),
                        "ended_at": None,
                    }
                    for sid, user in self.sessions.items()
                    if user == owner
                ],
            )
        if path == "/rest/v1/questions":
            return httpx.Response(
                200, json=[q for q in self.questions if q["user_id"] == owner]
            )
        if operation == "queue_observation_delete":
            row = self.rows.get(body["p_id"])
            if not row or row["user_id"] != owner:
                return httpx.Response(404, json={})
            row["status"] = "deleting"
            self.enqueue(row)
            return httpx.Response(204)
        if operation == "cleanup_claim":
            for row in self.rows.values():
                if (
                    row["status"] == "deleting"
                    or row.get("expired")
                    or row.get("stale_pending")
                ):
                    row["status"] = "deleting"
                    self.enqueue(row)
            for path in self.images:
                if not any(
                    row["image_path"] == path for row in self.rows.values()
                ) and not any(j["image_path"] == path for j in self.jobs.values()):
                    key = str(uuid4())
                    self.jobs[key] = {
                        "id": key,
                        "observation_id": None,
                        "image_path": path,
                        "lease_token": str(uuid4()),
                    }
            return httpx.Response(200, json=list(self.jobs.values()))
        if operation == "cleanup_complete":
            job = self.jobs.pop(body["p_job"], None)
            key = job["observation_id"] if job else None
            self.rows.pop(key, None)
            for question in self.questions:
                question["evidence"] = [i for i in question["evidence"] if i != key]
            return httpx.Response(204)
        if operation == "cleanup_retry":
            return httpx.Response(204)
        if path == "/storage/v1/object/observations" and request.method == "DELETE":
            if not admin:
                return httpx.Response(403, json={})
            for prefix in body["prefixes"]:
                self.images.pop(prefix, None)
            return httpx.Response(200, json=[])
        if "/storage/v1/object/" in path:
            image_path = path.split("/observations/", 1)[1]
            row = next(
                (
                    r
                    for r in self.rows.values()
                    if r["image_path"] == image_path and r["user_id"] == owner
                ),
                None,
            )
            if not row:
                return httpx.Response(404, json={})
            if request.method == "POST" and row["status"] == "pending":
                self.images[image_path] = request.content
                return httpx.Response(200, json={})
            if (
                request.method == "GET"
                and row["status"] == "ready"
                and image_path in self.images
            ):
                return httpx.Response(
                    200,
                    content=self.images[image_path],
                    headers={"Content-Type": "image/jpeg"},
                )
            return httpx.Response(404, json={})
        return httpx.Response(404, json={})

    def enqueue(self, row):
        self.jobs.setdefault(
            row["id"],
            {
                "id": row["id"],
                "observation_id": row["id"],
                "image_path": row["image_path"],
                "lease_token": str(uuid4()),
                "user_id": row["user_id"],
            },
        )


@pytest.fixture
def cloud(monkeypatch):
    result = CloudMock()
    monkeypatch.setenv("SUPABASE_URL", "https://mock.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "public-test-key")
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)
    monkeypatch.setattr(
        lifespan_module,
        "cloud_http_client",
        lambda: httpx.AsyncClient(transport=httpx.MockTransport(result.handle)),
    )
    return result


@pytest.fixture
def client(cloud):
    with TestClient(application.app) as result:
        yield result


@pytest.fixture(autouse=True)
def isolate_optional_local_assets(monkeypatch):
    # Provider/model execution has separate explicit experiments. Unit tests stay reproducible.
    monkeypatch.delenv("YOLO_MODEL", raising=False)
    monkeypatch.delenv("TESSDATA_DIR", raising=False)
    monkeypatch.setenv("WEBRTC_STUN_URL", "")
    monkeypatch.setattr(runtime.model_template, "model", None)
    monkeypatch.setattr(runtime, "embedder", None)
    monkeypatch.setattr(runtime, "embedding_error", None)


@pytest.fixture(autouse=True)
def isolate_gemini_account(monkeypatch, tmp_path):
    from backend.services.assistant import gemini_policy, reasoning

    gemini_policy.observed.clear()
    reasoning.duplicate_cache.clear()
    monkeypatch.setenv("GEMINI_FREE_TIER_RECEIPT", str(tmp_path / "missing-proof.json"))
    monkeypatch.setenv("GEMINI_USAGE_FILE", str(tmp_path / "usage.json"))


@pytest.fixture
def gemini_free(monkeypatch, tmp_path):
    """Synthetic eligibility ONLY for transport contract tests; no real provider calls."""
    import hashlib

    from backend.services.assistant.gemini_policy import LIVE_MODEL, VISION_MODEL

    def configure():
        monkeypatch.setenv("GEMINI_VISION_MODEL", VISION_MODEL)
        monkeypatch.setenv("GEMINI_LIVE_MODEL", LIVE_MODEL)
        key = __import__("os").getenv("GEMINI_API_KEY", "contract-only-key")
        monkeypatch.setenv("GEMINI_API_KEY", key)
        monkeypatch.setenv("ALLOW_CLOUD_IMAGES", "true")
        monkeypatch.setenv("ALLOW_GEMINI_LIVE", "true")
        monkeypatch.setenv("FREE_TIER_CONFIRMED", "true")
        path = tmp_path / "contract-proof.json"
        path.write_text(
            json.dumps(
                {
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                    "tier": "Free",
                    "billing_attached": False,
                    "project_id": "gen-lang-client-0825900537",
                    "key_project_verified": True,
                    "key_sha256": hashlib.sha256(key.encode()).hexdigest(),
                    "models": {
                        m: {
                            "available": True,
                            "rpm": 50,
                            "rpd": 100,
                            "tpm": 100000,
                            "concurrent_sessions": 2,
                        }
                        for m in (VISION_MODEL, LIVE_MODEL)
                    },
                }
            )
        )
        monkeypatch.setenv("GEMINI_FREE_TIER_RECEIPT", str(path))
        return path

    return configure
