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


def test_magi_video_reads_nested_output_and_sends_image_urls():
    seen = {}

    def handler(req):
        if req.method == "POST":
            assert req.url.path == "/v1/magi/generate"
            seen["body"], seen["key"] = json.loads(req.content), req.headers.get("idempotency-key")
            return httpx.Response(201, json={"task_uuid": "m1", "model": "magi-2", "status": "pending"})
        assert req.url.path == "/v1/magi/generations/m1"
        return httpx.Response(200, json={"task_uuid": "m1", "status": "completed", "error": None,
                                         "output": {"video_urls": ["https://cdn/m1.mp4"], "last_frame_url": None}})

    res = make(handler).generate_video("fox", family="magi", duration=6, image_url="https://x/a.png",
                                       generate_audio=False, wait=True)
    assert res.url == "https://cdn/m1.mp4" and res.task.kind == "video"
    assert seen["body"] == {"prompt": "fox", "model": "magi-2", "duration": 6, "image_urls": ["https://x/a.png"],
                            "generate_audio": False}
    assert seen["key"]


@pytest.mark.parametrize(("code", "cls"), [("CONTENT_REJECTED", rb.ContentRejected), ("INVALID_MEDIA", rb.InvalidInput),
                                           ("SERVICE_UNAVAILABLE", rb.ServiceUnavailable),
                                           ("GENERATION_FAILED", rb.GenerationFailed)])
def test_seedance_magi_error_code_is_read_from_error_object(code, cls):
    def handler(req):
        if req.method == "POST":
            return httpx.Response(201, json={"task_uuid": "s1"})
        return httpx.Response(200, json={"status": "failed", "output": None, "error": {"code": code, "message": "m"}})

    with pytest.raises(cls) as exc:
        make(handler).generate_video("x", family="seedance", wait=True)
    assert exc.value.code == code


def test_unknown_family_is_routed_from_the_live_catalog(monkeypatch):
    monkeypatch.delitem(rb.ROUTES, "brand-new", raising=False)
    catalog = {"models": [{"slug": "brand-new", "category": "video", "variants": [
        {"id": "v1", "endpoint": "/v1/brand/generate", "pollEndpoint": "/v1/brand/generations/{generation_id}",
         "idempotency": True}]}]}

    def handler(req):
        if req.url.path == "/v1/data/models/api":
            return httpx.Response(200, json=catalog)
        if req.method == "POST":
            assert req.url.path == "/v1/brand/generate"
            return httpx.Response(201, json={"generation_id": "g9"})
        assert req.url.path == "/v1/brand/generations/g9"
        return httpx.Response(200, json={"status": "completed", "video_url": "https://cdn/g9.mp4"})

    client = make(handler)
    task = client.create("brand-new", {"prompt": "x", "model": "v1"})
    assert task.id == "g9" and task.kind == "video" and rb.ROUTES["brand-new"].idempotent
    assert client.wait(task).url == "https://cdn/g9.mp4"
    with pytest.raises(rb.InvalidRequest):
        client.create("does-not-exist", {"prompt": "x"})
    rb.ROUTES.pop("brand-new", None)


def test_webhook_with_nested_output_and_error():
    assert rb.parse_webhook({"task_uuid": "m1", "status": "completed",
                             "output": {"video_urls": ["https://cdn/m1.mp4"]}, "error": None}) == \
        ("m1", "completed", ["https://cdn/m1.mp4"], None)
    assert rb.parse_webhook({"task_uuid": "m2", "status": "failed", "output": None,
                             "error": {"code": "CONTENT_REJECTED", "message": "m"}})[3] == "CONTENT_REJECTED"


def test_async_magi_video():
    def handler(req):
        if req.method == "POST":
            return httpx.Response(201, json={"task_uuid": "a1"})
        return httpx.Response(200, json={"status": "completed", "output": {"video_urls": ["https://cdn/a1.mp4"]}})

    async def run():
        async with make(handler, rb.AsyncRunblob) as client:
            return await client.generate_video("x", family="magi", wait=True)

    assert asyncio.run(run()).url == "https://cdn/a1.mp4"


def test_seedance_mini_reference_field():
    bodies = []

    def handler(req):
        bodies.append(json.loads(req.content))
        return httpx.Response(201, json={"task_uuid": "s1"})

    client = make(handler)
    client.generate_video("x", family="seedance", image_url="https://x/a.png")
    client.generate_video("x", family="seedance", model="seedance-2.5-flash", image_url="https://x/a.png")
    assert bodies[0]["model"] == "seedance-2.0-mini" and bodies[0]["reference_image_urls"] == ["https://x/a.png"]
    assert bodies[1]["image_urls"] == ["https://x/a.png"] and "reference_image_urls" not in bodies[1]


def test_veo_video_uses_generation_id_and_error_message():
    seen = {}

    def handler(req):
        if req.method == "POST":
            assert req.url.path == "/v1/veo/generate"
            seen["body"] = json.loads(req.content)
            return httpx.Response(201, json={"generation_id": "v1", "status": "pending", "seed": 1, "price": "0.25"})
        assert req.url.path == "/v1/veo/generations/v1"
        return httpx.Response(200, json={"generation_id": "v1", "status": "failed", "video_url": None,
                                         "error": {"message": "CONTENT_POLICY_VIOLATION", "details": {}}})

    with pytest.raises(rb.ContentRejected) as exc:
        make(handler).generate_video("sunset", family="veo", aspect_ratio="16:9", wait=True)
    assert exc.value.code == "CONTENT_POLICY_VIOLATION"
    assert seen["body"] == {"prompt": "sunset", "model": "veo_3_fast", "aspect_ratio": "16:9"}
