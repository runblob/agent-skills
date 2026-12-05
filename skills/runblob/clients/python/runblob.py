"""Runblob client for Python — one file, drop it into your project.

    pip install httpx

Features: sync and async clients, connection pooling, retries with exponential backoff + jitter on
network errors / 429 / 5xx, idempotency keys (a retry never creates a second paid task), waiting for
results with sensible per-model timeouts, bounded-concurrency batches, typed results and errors,
webhook payload parsing.

    from runblob import Runblob
    rb = Runblob()                                # reads RUNBLOB_API_KEY
    img = rb.generate_image("A red fox in snow", model="pro", quality="2k")
    print(img.url)

    from runblob import AsyncRunblob
    async with AsyncRunblob() as rb:
        results = await rb.generate_images(["a cat", "a dog"], model="v2_lite", concurrency=8)
"""

from __future__ import annotations

import asyncio
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Iterable, Literal

import httpx

__all__ = [
    "Runblob", "AsyncRunblob", "Task", "Result", "RunblobError", "AuthError", "InsufficientBalance",
    "ContentRejected", "InvalidInput", "InvalidRequest", "RateLimited", "GenerationFailed",
    "ServiceUnavailable", "TaskTimeout", "parse_webhook",
]

DEFAULT_BASE_URL = "https://platform.runblob.io"
Kind = Literal["image", "video"]

# ── endpoints ──────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class _Route:
    create: str
    status: str          # with {id}
    id_field: str        # task_uuid | generation_id
    kind: Kind
    idempotent: bool = False  # the API honours Idempotency-Key: a repeated create returns the same task


ROUTES: dict[str, _Route] = {
    "nano-banana": _Route("/v1/gemini/generate", "/v1/gemini/generations/{id}", "task_uuid", "image", idempotent=True),
    "chatgpt-image": _Route("/v1/chatgpt-images/generate", "/v1/chatgpt-images/generations/{id}", "task_uuid", "image"),
    "kling-image": _Route("/v1/kling/image/generate", "/v1/kling/image/generations/{id}", "generation_id", "image"),
    "kling-o1-photo": _Route("/v1/kling/o1-photo/generate", "/v1/kling/o1-photo/generations/{id}", "generation_id", "image"),
    "kling-o3-photo": _Route("/v1/kling/o3-photo/generate", "/v1/kling/o3-photo/generations/{id}", "generation_id", "image"),
    "kling-video": _Route("/v1/kling/generate", "/v1/kling/generations/{id}", "generation_id", "video"),
    "kling-o1-video": _Route("/v1/kling/o1-video/generate", "/v1/kling/o1-video/generations/{id}", "generation_id", "video"),
    "kling-o3-video": _Route("/v1/kling/o3-video/generate", "/v1/kling/o3-video/generations/{id}", "generation_id", "video"),
    "seedance": _Route("/v1/seedance/generate", "/v1/seedance/generations/{id}", "task_uuid", "video", idempotent=True),
    "magi": _Route("/v1/magi/generate", "/v1/magi/generations/{id}", "task_uuid", "video", idempotent=True),
    "veo": _Route("/v1/veo/generate", "/v1/veo/generations/{id}", "generation_id", "video"),
}
# Families missing above (new models) are looked up in the live catalog on first use, see _route_from_catalog.

# Model sent when generate_video() is called without one.
DEFAULT_VIDEO_MODEL = {"kling-video": "kling_2.5_turbo", "seedance": "seedance-2.0-mini", "magi": "magi-2",
                       "veo": "veo_3_fast"}
# These families take reference images as `image_urls` (a list) instead of Kling's `image_url`.
_IMAGE_URLS_FAMILIES = {"seedance", "magi"}

# Transport errors raised before the request left this machine: always safe to retry.
_NOT_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)

# How long to wait before treating a task as lost (seconds). Shorter client timeouts drop results.
DEFAULT_WAIT = {"image": 360, "video": 2700}
POLL_EVERY = {"image": 5.0, "video": 20.0}

# ── errors ─────────────────────────────────────────────────────────────────────────────────────


class RunblobError(Exception):
    """Base error. `code` is the public Runblob code, `retryable` says if retrying the same input can help."""

    retryable = False

    def __init__(self, message: str, *, code: str | None = None, status: int | None = None,
                 task_id: str | None = None) -> None:
        super().__init__(message)
        self.code, self.status, self.task_id = code, status, task_id


class AuthError(RunblobError): ...
class InsufficientBalance(RunblobError): ...
class ContentRejected(RunblobError): ...      # change the prompt/references; retrying the same input fails
class InvalidInput(RunblobError): ...         # unreachable / unsupported reference file
class InvalidRequest(RunblobError): ...       # wrong parameters for the model


class RateLimited(RunblobError):
    retryable = True


class GenerationFailed(RunblobError):
    retryable = True                           # refunded; a fresh attempt usually succeeds


class ServiceUnavailable(RunblobError):
    retryable = True


class OutcomeUnknown(RunblobError):
    """A create request may have reached runblob, but no answer came back (timeout, dropped connection, 5xx).

    For models without idempotency a blind retry could start a second paid task, so the client does not retry.
    Look at your recent tasks (or wait for the webhook) before creating it again."""


class TaskTimeout(RunblobError):
    """The task is still running on Runblob. Keep its id and check later — do not create a new one."""


_CONTENT = {"MODERATION_FAILED", "CONTENT_POLICY_VIOLATION", "SENSITIVE_CONTENT", "COPYRIGHT_RESTRICTED",
            "OPENAI_DECLINED", "NO_CHARACTER_IN_IMAGE", "NO_CHARACTER_IN_VIDEO", "CONTENT_REJECTED"}
_INPUT = {"URL_UNAVAILABLE", "IMAGE_INACCESSIBLE", "INVALID_IMAGE", "UNSUPPORTED_IMAGE_FORMAT",
          "UNSUPPORTED_FILE_TYPE", "IMAGE_TOO_LARGE", "FILE_TOO_LARGE", "INVALID_IMAGE_RATIO", "INVALID_MEDIA"}


def _task_error(code: str | None, task_id: str) -> RunblobError:
    c = (code or "TASK_FAILED").upper()
    if c in _CONTENT:
        return ContentRejected(f"declined by content policy ({c})", code=c, task_id=task_id)
    if c in _INPUT:
        return InvalidInput(f"reference file could not be used ({c})", code=c, task_id=task_id)
    if c in ("INVALID_VIDEO_DURATION", "INVALID_REQUEST"):
        return InvalidRequest(c, code=c, task_id=task_id)
    if c in ("SERVICE_UNAVAILABLE", "RATE_LIMITED"):
        return ServiceUnavailable(f"temporarily unavailable ({c}); refunded, retry later", code=c, task_id=task_id)
    return GenerationFailed(f"generation failed ({c}); refunded", code=c, task_id=task_id)


def _http_error(resp: httpx.Response) -> RunblobError:
    try:
        detail = resp.json().get("detail")
    except ValueError:
        detail = None
    code = detail.get("code") if isinstance(detail, dict) else detail if isinstance(detail, str) else None
    msg = f"HTTP {resp.status_code}: {code or resp.reason_phrase}"
    s = resp.status_code
    if s in (401, 403):
        return AuthError(msg, code=code, status=s)
    if s == 402 or code == "INSUFFICIENT_CREDITS":
        return InsufficientBalance(msg, code=code, status=s)
    if s == 429:
        return RateLimited(msg, code=code, status=s)
    if s in (400, 409, 413, 422):
        return InvalidRequest(msg, code=code, status=s)
    if s >= 500:
        return ServiceUnavailable(msg, code=code, status=s)
    return RunblobError(msg, code=code, status=s)


# ── results ────────────────────────────────────────────────────────────────────────────────────


@dataclass
class Task:
    id: str
    family: str
    status: str = "pending"               # pending | processing | completed | failed

    @property
    def kind(self) -> Kind:
        return ROUTES[self.family].kind


@dataclass
class Result:
    task: Task
    urls: list[str] = field(default_factory=list)

    @property
    def url(self) -> str:
        return self.urls[0]


def _urls(data: dict[str, Any], kind: Kind) -> list[str]:
    keys = ("video_url", "video_urls") if kind == "video" else ("result_image_url", "image_url", "image_urls")
    nested = data.get("output") if isinstance(data.get("output"), dict) else {}   # Seedance, MAGI: output.video_urls
    out: list[str] = []
    for key in keys:
        value = data.get(key) if data.get(key) is not None else nested.get(key)
        for u in value if isinstance(value, list) else [value]:
            if isinstance(u, str) and u and u not in out:
                out.append(u)
    return out


def _error_code(data: dict[str, Any]) -> str | None:
    """Public error code of a failed task: `message` (most products), `error.code` (Seedance, MAGI)
    or `error.message` (Veo)."""
    error = data.get("error")
    return data.get("message") or ((error.get("code") or error.get("message")) if isinstance(error, dict) else None)


def parse_webhook(payload: dict[str, Any]) -> tuple[str, str, list[str], str | None]:
    """Webhook body → (task_id, status, result_urls, error_code). Works for every Runblob product."""
    task_id = payload.get("task_uuid") or payload.get("generation_id") or ""
    output = payload.get("output") if isinstance(payload.get("output"), dict) else {}
    video = any(k in payload or k in output for k in ("video_url", "video_urls"))
    kind: Kind = "video" if video else "image"
    return task_id, payload.get("status", ""), _urls(payload, kind), _error_code(payload)


def _route_from_catalog(models: list[dict[str, Any]], family: str) -> _Route:
    """Route of a family the client does not know yet, from GET /v1/data/models/api."""
    for fam in models:
        if fam.get("slug") != family:
            continue
        for v in fam.get("variants") or []:
            create, status = v.get("endpoint"), v.get("pollEndpoint")
            if create and status and "{" in status:
                id_field = status[status.index("{") + 1:status.index("}")]
                kind: Kind = "image" if fam.get("category") == "image" else "video"
                return _Route(create, status.replace("{" + id_field + "}", "{id}"), id_field, kind,
                              idempotent=bool(v.get("idempotency")))
    raise InvalidRequest(f"unknown model family {family!r}; see Runblob.models() for the catalog")


# ── request building ───────────────────────────────────────────────────────────────────────────


def _image_body(family: str, prompt: str, model: str | None, quality: str | None, aspect_ratio: str | None,
                images: list[str] | None, callback_url: str | None, extra: dict[str, Any]) -> dict[str, Any]:
    body: dict[str, Any] = {"prompt": prompt}
    if model:
        body["model"] = model
    if family == "nano-banana":
        body["quality"] = quality or "standard"
        body["aspect_ratio"] = aspect_ratio or "auto"
        if images:
            body["images"] = images
    elif family == "chatgpt-image":
        body["quality"] = quality or "sunburst"
        if aspect_ratio and aspect_ratio != "auto":   # omit to let the model choose
            body["aspect_ratio"] = aspect_ratio
        if images:
            body["images"] = images
    else:  # Kling images
        if quality:
            body["img_resolution"] = quality
        if aspect_ratio:
            body["aspect_ratio"] = aspect_ratio
        if images:
            body["images_url"] = images
    if callback_url:
        body["callback_url"] = callback_url
    body.update(extra)
    return body


def _video_body(family: str, prompt: str, model: str | None, duration: int | str | None, aspect_ratio: str | None,
                image_url: str | None, callback_url: str | None, extra: dict[str, Any]) -> dict[str, Any]:
    body: dict[str, Any] = {"prompt": prompt}
    if family != "kling-o1-video":
        chosen = model or DEFAULT_VIDEO_MODEL.get(family)
        if chosen:
            body["model"] = chosen
    if duration is not None:
        body["duration"] = duration
    if aspect_ratio:
        body["aspect_ratio"] = aspect_ratio
    if image_url:
        if family in _IMAGE_URLS_FAMILIES:
            # Seedance 2.0 Mini names its reference list differently from every other Seedance / MAGI model.
            body["reference_image_urls" if body.get("model") == "seedance-2.0-mini" else "image_urls"] = [image_url]
        else:
            body["image_url"] = image_url
    if callback_url:
        body["callback_url"] = callback_url
    body.update(extra)
    return body


def _family_for_image_model(model: str) -> str:
    if model.startswith("chatgpt-"):
        return "chatgpt-image"
    if model.startswith("kling-image"):
        return "kling-image"
    return "nano-banana"


def _backoff(attempt: int, base: float = 0.5, cap: float = 20.0) -> float:
    return min(cap, base * 2 ** attempt) * (0.5 + random.random() / 2)   # exponential + jitter


# ── sync client ────────────────────────────────────────────────────────────────────────────────


class Runblob:
    """Synchronous client. Reuse one instance (it keeps a connection pool); close() or use `with`."""

    def __init__(self, api_key: str | None = None, *, base_url: str = DEFAULT_BASE_URL, timeout: float = 30.0,
                 max_retries: int = 3, http: httpx.Client | None = None) -> None:
        key = api_key or os.environ.get("RUNBLOB_API_KEY")
        if not key:
            raise AuthError("Set RUNBLOB_API_KEY or pass api_key")
        self.max_retries = max_retries
        self._http = http or httpx.Client(
            base_url=base_url, timeout=timeout, headers={"Authorization": f"Bearer {key}"},
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
        )

    def __enter__(self) -> "Runblob":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def _request(self, method: str, path: str, *, replay_safe: bool = True, **kw: Any) -> Any:
        """replay_safe=False (create on a model without idempotency): retry only when the request surely did not
        start a task — the connection was never made, 429 or 503 — and raise OutcomeUnknown otherwise."""
        for attempt in range(self.max_retries + 1):
            try:
                resp = self._http.request(method, path, **kw)
            except httpx.TransportError as exc:
                if not replay_safe and not isinstance(exc, _NOT_SENT):
                    raise OutcomeUnknown(f"no answer to the create request ({type(exc).__name__}); "
                                         "check your recent tasks before retrying") from exc
                if attempt == self.max_retries:
                    raise ServiceUnavailable(f"network error: {type(exc).__name__}") from exc
                time.sleep(_backoff(attempt))
                continue
            if resp.status_code < 400:
                return resp.json()
            err = _http_error(resp)
            if not replay_safe and resp.status_code >= 500 and resp.status_code != 503:
                raise OutcomeUnknown(f"{err}: the task may have been created; check your recent tasks before retrying",
                                     code=err.code, status=err.status)
            if err.retryable and attempt < self.max_retries:
                time.sleep(float(resp.headers.get("Retry-After") or _backoff(attempt)))
                continue
            raise err
        raise ServiceUnavailable("unreachable")

    # account
    def balance(self) -> float:
        return float(self._request("GET", "/v1/data/api-balance")["balance"])

    def models(self) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/data/models/api")["models"]

    def check_prompt(self, prompt: str = "", images: list[str] | None = None) -> dict[str, Any]:
        """Free: {'risk': 'low'|'medium'|'high', 'flags': [...]} — run before risky paid requests."""
        return self._request("POST", "/v1/gemini/prompt-check", json={"prompt": prompt, "images": images or []})

    def diagnostics(self, hours: int = 24) -> dict[str, Any]:
        return self._request("GET", "/v1/data/diagnostics", params={"hours": hours})

    def route(self, family: str) -> _Route:
        """Endpoints of a model family: built in, or read once from the live catalog for newer families."""
        if family not in ROUTES:
            ROUTES[family] = _route_from_catalog(self.models(), family)
        return ROUTES[family]

    # tasks
    def create(self, family: str, body: dict[str, Any], *, idempotency_key: str | None = None) -> Task:
        """Start a task. The same idempotency_key on retry returns the same task (Nano Banana, Seedance, MAGI)."""
        route = self.route(family)
        headers = {"Idempotency-Key": idempotency_key or uuid.uuid4().hex}
        data = self._request("POST", route.create, json=body, headers=headers, replay_safe=route.idempotent)
        return Task(id=data[route.id_field], family=family, status=data.get("status", "pending"))

    def get(self, task: Task) -> Result | None:
        """Result if finished, None if still running. Raises the task's error if it failed."""
        data = self._request("GET", self.route(task.family).status.format(id=task.id))
        task.status = data.get("status", task.status)
        if task.status == "completed":
            return Result(task, _urls(data, task.kind))
        if task.status == "failed":
            raise _task_error(_error_code(data), task.id)
        return None

    def wait(self, task: Task, timeout: float | None = None) -> Result:
        deadline = time.monotonic() + (timeout or DEFAULT_WAIT[task.kind])
        delay = 2.0 if task.kind == "image" else 10.0
        while True:
            result = self.get(task)
            if result is not None:
                return result
            if time.monotonic() >= deadline:
                raise TaskTimeout(f"task {task.id} still {task.status}; check it later", task_id=task.id)
            time.sleep(delay)
            delay = min(POLL_EVERY[task.kind], delay * 1.5)

    # convenience
    def generate_image(self, prompt: str, *, model: str = "v2_lite", quality: str | None = None,
                       aspect_ratio: str | None = None, images: list[str] | None = None,
                       callback_url: str | None = None, idempotency_key: str | None = None,
                       wait: bool = True, timeout: float | None = None, **extra: Any) -> Result | Task:
        family = _family_for_image_model(model)
        body = _image_body(family, prompt, model, quality, aspect_ratio, images, callback_url, extra)
        task = self.create(family, body, idempotency_key=idempotency_key)
        return self.wait(task, timeout) if wait else task

    def generate_video(self, prompt: str, *, model: str | None = None, duration: int | str | None = None,
                       aspect_ratio: str | None = None, image_url: str | None = None,
                       callback_url: str | None = None, family: str = "kling-video",
                       idempotency_key: str | None = None, wait: bool = False, timeout: float | None = None,
                       **extra: Any) -> Result | Task:
        """Kling by default. family="seedance" / "magi" for those models; extra fields (image_urls,
        video_urls, audio_urls, elements, resolution, generate_audio…) go into the body as given."""
        body = _video_body(family, prompt, model, duration, aspect_ratio, image_url, callback_url, extra)
        task = self.create(family, body, idempotency_key=idempotency_key)
        return self.wait(task, timeout) if wait else task


# ── async client ───────────────────────────────────────────────────────────────────────────────


class AsyncRunblob:
    """Async client: same API with `await`, plus bounded-concurrency batches."""

    def __init__(self, api_key: str | None = None, *, base_url: str = DEFAULT_BASE_URL, timeout: float = 30.0,
                 max_retries: int = 3, http: httpx.AsyncClient | None = None) -> None:
        key = api_key or os.environ.get("RUNBLOB_API_KEY")
        if not key:
            raise AuthError("Set RUNBLOB_API_KEY or pass api_key")
        self.max_retries = max_retries
        self._http = http or httpx.AsyncClient(
            base_url=base_url, timeout=timeout, headers={"Authorization": f"Bearer {key}"},
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=40),
        )

    async def __aenter__(self) -> "AsyncRunblob":
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _request(self, method: str, path: str, *, replay_safe: bool = True, **kw: Any) -> Any:
        for attempt in range(self.max_retries + 1):
            try:
                resp = await self._http.request(method, path, **kw)
            except httpx.TransportError as exc:
                if not replay_safe and not isinstance(exc, _NOT_SENT):
                    raise OutcomeUnknown(f"no answer to the create request ({type(exc).__name__}); "
                                         "check your recent tasks before retrying") from exc
                if attempt == self.max_retries:
                    raise ServiceUnavailable(f"network error: {type(exc).__name__}") from exc
                await asyncio.sleep(_backoff(attempt))
                continue
            if resp.status_code < 400:
                return resp.json()
            err = _http_error(resp)
            if not replay_safe and resp.status_code >= 500 and resp.status_code != 503:
                raise OutcomeUnknown(f"{err}: the task may have been created; check your recent tasks before retrying",
                                     code=err.code, status=err.status)
            if err.retryable and attempt < self.max_retries:
                await asyncio.sleep(float(resp.headers.get("Retry-After") or _backoff(attempt)))
                continue
            raise err
        raise ServiceUnavailable("unreachable")

    async def balance(self) -> float:
        return float((await self._request("GET", "/v1/data/api-balance"))["balance"])

    async def check_prompt(self, prompt: str = "", images: list[str] | None = None) -> dict[str, Any]:
        return await self._request("POST", "/v1/gemini/prompt-check", json={"prompt": prompt, "images": images or []})

    async def models(self) -> list[dict[str, Any]]:
        return (await self._request("GET", "/v1/data/models/api"))["models"]

    async def route(self, family: str) -> _Route:
        if family not in ROUTES:
            ROUTES[family] = _route_from_catalog(await self.models(), family)
        return ROUTES[family]

    async def create(self, family: str, body: dict[str, Any], *, idempotency_key: str | None = None) -> Task:
        route = await self.route(family)
        headers = {"Idempotency-Key": idempotency_key or uuid.uuid4().hex}
        data = await self._request("POST", route.create, json=body, headers=headers, replay_safe=route.idempotent)
        return Task(id=data[route.id_field], family=family, status=data.get("status", "pending"))

    async def get(self, task: Task) -> Result | None:
        data = await self._request("GET", (await self.route(task.family)).status.format(id=task.id))
        task.status = data.get("status", task.status)
        if task.status == "completed":
            return Result(task, _urls(data, task.kind))
        if task.status == "failed":
            raise _task_error(_error_code(data), task.id)
        return None

    async def wait(self, task: Task, timeout: float | None = None) -> Result:
        deadline = time.monotonic() + (timeout or DEFAULT_WAIT[task.kind])
        delay = 2.0 if task.kind == "image" else 10.0
        while True:
            result = await self.get(task)
            if result is not None:
                return result
            if time.monotonic() >= deadline:
                raise TaskTimeout(f"task {task.id} still {task.status}; check it later", task_id=task.id)
            await asyncio.sleep(delay)
            delay = min(POLL_EVERY[task.kind], delay * 1.5)

    async def generate_image(self, prompt: str, *, model: str = "v2_lite", quality: str | None = None,
                             aspect_ratio: str | None = None, images: list[str] | None = None,
                             callback_url: str | None = None, idempotency_key: str | None = None,
                             wait: bool = True, timeout: float | None = None, **extra: Any) -> Result | Task:
        family = _family_for_image_model(model)
        body = _image_body(family, prompt, model, quality, aspect_ratio, images, callback_url, extra)
        task = await self.create(family, body, idempotency_key=idempotency_key)
        return await self.wait(task, timeout) if wait else task

    async def generate_video(self, prompt: str, *, model: str | None = None, duration: int | str | None = None,
                             aspect_ratio: str | None = None, image_url: str | None = None,
                             callback_url: str | None = None, family: str = "kling-video",
                             idempotency_key: str | None = None, wait: bool = False, timeout: float | None = None,
                             **extra: Any) -> Result | Task:
        body = _video_body(family, prompt, model, duration, aspect_ratio, image_url, callback_url, extra)
        task = await self.create(family, body, idempotency_key=idempotency_key)
        return await self.wait(task, timeout) if wait else task

    async def generate_images(self, prompts: Iterable[str], *, concurrency: int = 8,
                              **kwargs: Any) -> list[Result | RunblobError]:
        """Many images in parallel with at most `concurrency` in flight. Errors are returned, not raised,
        so one refusal does not cancel the batch. Order matches `prompts`."""
        sem = asyncio.Semaphore(concurrency)

        async def one(prompt: str) -> Result | RunblobError:
            async with sem:
                try:
                    return await self.generate_image(prompt, **kwargs)  # type: ignore[return-value]
                except RunblobError as exc:
                    return exc

        return await asyncio.gather(*(one(p) for p in prompts))
