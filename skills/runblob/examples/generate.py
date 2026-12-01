"""Runblob: generate an image and wait for it (Python 3.10+, `pip install httpx`).

RUNBLOB_API_KEY=sk-... python generate.py "A red fox in snow, watercolor"
"""

import os
import sys
import time
import uuid

import httpx

API = "https://platform.runblob.io"
HEADERS = {"Authorization": f"Bearer {os.environ['RUNBLOB_API_KEY']}"}


def generate_image(prompt: str, model: str = "v2_lite", quality: str = "standard", aspect_ratio: str = "1:1",
                   images: list[str] | None = None, timeout_sec: int = 360) -> str:
    """Nano Banana image → result URL. Raises RuntimeError with the public error code on failure."""
    body = {"model": model, "prompt": prompt, "quality": quality, "aspect_ratio": aspect_ratio}
    if images:
        body["images"] = images
    # Same key on retry = same task, no second charge.
    headers = {**HEADERS, "Idempotency-Key": str(uuid.uuid4())}
    with httpx.Client(base_url=API, timeout=30) as client:
        r = client.post("/v1/gemini/generate", json=body, headers=headers)
        r.raise_for_status()
        task = r.json()["task_uuid"]
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            s = client.get(f"/v1/gemini/generations/{task}", headers=HEADERS).json()
            if s["status"] == "completed":
                return s["result_image_url"]
            if s["status"] == "failed":
                raise RuntimeError(s.get("message") or "TASK_FAILED")  # refunded automatically
            time.sleep(5)
    raise TimeoutError(f"task {task} still running; check it later instead of creating a new one")


if __name__ == "__main__":
    print(generate_image(" ".join(sys.argv[1:]) or "A red fox in snow, watercolor"))
