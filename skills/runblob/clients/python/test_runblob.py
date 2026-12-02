"""Offline tests for runblob.py (pytest, httpx mock transport). Run: pytest -q test_runblob.py"""

import asyncio
import json

import httpx
import pytest

import runblob as rb


def make(handler, cls=rb.Runblob):
    transport = httpx.MockTransport(handler)
    if cls is rb.Runblob:
        http = httpx.Client(base_url=rb.DEFAULT_BASE_URL, transport=transport, headers={"Authorization": "Bearer sk-x"})
    else:
        http = httpx.AsyncClient(base_url=rb.DEFAULT_BASE_URL, transport=transport, headers={"Authorization": "Bearer sk-x"})
    return cls("sk-x", http=http)


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    monkeypatch.setattr(rb.time, "sleep", lambda s: None)
    monkeypatch.setattr(rb, "_backoff", lambda attempt, **k: 0)
    monkeypatch.setattr(rb, "POLL_EVERY", {"image": 0, "video": 0})

    async def no_sleep(_):
        return None
    monkeypatch.setattr(rb.asyncio, "sleep", no_sleep)


def test_generate_image_waits_and_reuses_idempotency_key_on_retry():
    keys, polls = [], {"n": 0}

    def handler(req: httpx.Request):
        if req.url.path == "/v1/gemini/generate":
            keys.append(req.headers["idempotency-key"])
            body = json.loads(req.content)
            assert body == {"prompt": "fox", "model": "pro", "quality": "2k", "aspect_ratio": "1:1"}
            if len(keys) == 1:
                return httpx.Response(503, json={"detail": "busy"})
            return httpx.Response(201, json={"task_uuid": "t1", "status": "pending"})
        polls["n"] += 1
        if polls["n"] < 3:
            return httpx.Response(200, json={"status": "processing"})
        return httpx.Response(200, json={"status": "completed", "result_image_url": "https://cdn/x.png"})

    res = make(handler).generate_image("fox", model="pro", quality="2k", aspect_ratio="1:1")
    assert res.url == "https://cdn/x.png" and res.task.id == "t1"
    assert len(keys) == 2 and keys[0] == keys[1]          # retry kept the same key → no double charge


def test_failed_task_maps_to_typed_errors():
    def handler(req):
        if req.method == "POST":
            return httpx.Response(201, json={"task_uuid": "t1"})
        return httpx.Response(200, json={"status": "failed", "message": "MODERATION_FAILED"})

    with pytest.raises(rb.ContentRejected) as exc:
        make(handler).generate_image("x")
    assert exc.value.code == "MODERATION_FAILED" and not exc.value.retryable


def test_http_errors():
    client = make(lambda req: httpx.Response(402, json={"detail": "INSUFFICIENT_CREDITS"}))
    with pytest.raises(rb.InsufficientBalance):
        client.generate_image("x")
    client = make(lambda req: httpx.Response(401, json={"detail": "Invalid API key format"}))
    with pytest.raises(rb.AuthError):
        client.balance()


def test_chatgpt_auto_ratio_omitted_and_kling_fields():
    seen = {}

    def handler(req):
        seen[req.url.path] = json.loads(req.content)
        key = "generation_id" if "/kling/" in req.url.path else "task_uuid"
        return httpx.Response(201, json={key: "t"})

    c = make(handler)
    c.generate_image("x", model="chatgpt-2.6", aspect_ratio="auto", wait=False)
    c.generate_image("x", model="kling-image-4", quality="4k", images=["https://a/b.jpg"], wait=False)
    task = c.generate_video("waves", model="kling_4", duration=10, quality=1080)
    assert seen["/v1/chatgpt-images/generate"] == {"prompt": "x", "model": "chatgpt-2.6", "quality": "sunburst"}
    assert seen["/v1/kling/image/generate"] == {"prompt": "x", "model": "kling-image-4", "img_resolution": "4k",
                                               "images_url": ["https://a/b.jpg"]}
    assert seen["/v1/kling/generate"] == {"prompt": "waves", "model": "kling_4", "duration": 10, "quality": 1080}
    assert isinstance(task, rb.Task) and task.kind == "video"


def test_timeout_keeps_task_id():
    def handler(req):
        if req.method == "POST":
            return httpx.Response(201, json={"task_uuid": "t9"})
        return httpx.Response(200, json={"status": "processing"})

    with pytest.raises(rb.TaskTimeout) as exc:
        make(handler).generate_image("x", timeout=0.01)
    assert exc.value.task_id == "t9"


def test_async_batch_returns_errors_in_place():
    def handler(req):
        if req.method == "POST":
            prompt = json.loads(req.content)["prompt"]
            return httpx.Response(201, json={"task_uuid": prompt})
        tid = req.url.path.rsplit("/", 1)[-1]
        if tid == "bad":
            return httpx.Response(200, json={"status": "failed", "message": "URL_UNAVAILABLE"})
        return httpx.Response(200, json={"status": "completed", "result_image_url": f"https://cdn/{tid}.png"})

    async def run():
        async with make(handler, rb.AsyncRunblob) as c:
            return await c.generate_images(["a", "bad", "c"], concurrency=2)

    out = asyncio.run(run())
    assert out[0].url == "https://cdn/a.png" and isinstance(out[1], rb.InvalidInput) and out[2].url.endswith("c.png")


def test_parse_webhook():
    assert rb.parse_webhook({"generation_id": "g", "status": "completed", "video_url": "https://v"}) == \
        ("g", "completed", ["https://v"], None)
    assert rb.parse_webhook({"task_uuid": "t", "status": "failed", "result_image_url": None, "message": "API_ERROR"}) == \
        ("t", "failed", [], "API_ERROR")


# ── no double charge: creates on models without idempotency are never retried blindly ──────────

KLING_BODY = {"model": "kling_2.5_turbo", "prompt": "car", "duration": "5"}


def _kling(outcome):
    calls = {"n": 0}

    def handler(req: httpx.Request):
        calls["n"] += 1
        return outcome(req, calls["n"])
    return make(handler), calls


@pytest.mark.parametrize("exc", [httpx.ReadTimeout("t"), httpx.RemoteProtocolError("closed")])
def test_kling_create_without_answer_is_not_retried(exc):
    def outcome(req, n):
        raise exc
    client, calls = _kling(outcome)
    with pytest.raises(rb.OutcomeUnknown):
        client.create("kling-video", KLING_BODY)
    assert calls["n"] == 1


@pytest.mark.parametrize("status", [500, 502, 504])
def test_kling_create_5xx_is_not_retried(status):
    client, calls = _kling(lambda req, n: httpx.Response(status, json={"detail": "x"}))
    with pytest.raises(rb.OutcomeUnknown):
        client.create("kling-video", KLING_BODY)
    assert calls["n"] == 1


def test_kling_create_retries_when_surely_not_started():
    def outcome(req, n):
        if n == 1:
            raise httpx.ConnectError("refused")           # never reached the server
        if n == 2:
            return httpx.Response(429, json={"detail": "rate limited"})
        if n == 3:
            return httpx.Response(503, json={"detail": "MAINTENANCE"})
        return httpx.Response(201, json={"generation_id": "g-1", "status": "pending"})
    client, calls = _kling(outcome)
    assert client.create("kling-video", KLING_BODY).id == "g-1" and calls["n"] == 4


def test_chatgpt_create_is_also_protected():
    def handler(req):
        raise httpx.ReadTimeout("t")
    with pytest.raises(rb.OutcomeUnknown):
        make(handler).create("chatgpt-image", {"model": "chatgpt-2.6", "prompt": "cat"})


def test_nano_banana_create_retries_with_the_same_key():
    keys = []

    def handler(req):
        keys.append(req.headers["idempotency-key"])
        if len(keys) < 3:
            raise httpx.ReadTimeout("t")
        return httpx.Response(201, json={"task_uuid": "t-1", "status": "pending"})
    assert make(handler).create("nano-banana", {"model": "pro", "prompt": "fox"}).id == "t-1"
    assert len(keys) == 3 and len(set(keys)) == 1


def test_async_kling_create_is_protected():
    def handler(req):
        return httpx.Response(502, json={"detail": "bad gateway"})
    client = make(handler, rb.AsyncRunblob)
    with pytest.raises(rb.OutcomeUnknown):
        asyncio.run(client.create("kling-video", KLING_BODY))
