"""Runblob webhook receiver (FastAPI). Pass its public https URL as `callback_url` when creating a task.

pip install fastapi uvicorn && uvicorn webhook_receiver:app --port 8000
"""

from fastapi import BackgroundTasks, FastAPI, Request

app = FastAPI()
processed: set[str] = set()  # use your database in production


def handle(event: dict) -> None:
    task_id = event.get("task_uuid") or event.get("generation_id")
    if event["status"] == "completed":
        url = event.get("result_image_url") or event.get("image_url") or event.get("video_url")
        print("done", task_id, url)  # download and store the file if you need it long term
    else:
        print("failed", task_id, event.get("message"))  # already refunded by Runblob


@app.post("/webhooks/runblob")
async def runblob_webhook(request: Request, background: BackgroundTasks):
    event = await request.json()
    task_id = event.get("task_uuid") or event.get("generation_id")
    key = f"{task_id}:{event.get('status')}"
    if key not in processed:  # the same event can arrive more than once
        processed.add(key)
        background.add_task(handle, event)
    return {"ok": True}  # answer 200 fast; slow handlers cause retries
