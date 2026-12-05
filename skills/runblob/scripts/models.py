#!/usr/bin/env python3
"""The live runblob model catalog: every model, its endpoint, fields, limits and price.

No dependencies (Python 3.9+ standard library). The catalog is the source of truth: new models and
changed limits show up here before any document is updated.

    python3 models.py                      # every model, one line each (public prices)
    RUNBLOB_API_KEY=sk-... python3 models.py   # same, with the key owner's own prices
    python3 models.py --type video         # only video (or: image)
    python3 models.py magi/magi-2          # one model: fields, limits, a request body and a curl
    python3 models.py --json               # the normalized list as JSON (for scripts)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request

BASE = os.environ.get("RUNBLOB_BASE_URL", "https://platform.runblob.io").rstrip("/")


def fetch() -> list[dict]:
    key = os.environ.get("RUNBLOB_API_KEY")
    path = "/v1/data/models/api" if key else "/v1/data/models"
    req = urllib.request.Request(BASE + path, headers={"Accept": "application/json", "User-Agent": "runblob-skill"})
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp).get("models", [])


def normalize(families: list[dict]) -> list[dict]:
    out = []
    for fam in families:
        for v in fam.get("variants") or []:
            if v.get("restricted") or not v.get("endpoint"):
                continue
            poll = v.get("pollEndpoint") or ""
            id_field = poll[poll.find("{") + 1:poll.find("}")] if "{" in poll else None
            out.append({
                "id": f"{fam['slug']}/{v['id']}",
                "name": f"{fam.get('name', '')} {v.get('name', '')}".strip(),
                "vendor": fam.get("provider"),
                "type": "image" if fam.get("category") == "image" else "video",
                "endpoint": v["endpoint"],
                "status_endpoint": poll or None,
                "task_id_field": id_field,
                "model": v.get("apiModel"),
                "fixed_fields": v.get("body") or {},
                "modes": v.get("modes") or [],
                "resolution_field": v.get("resolutionField"),
                "resolutions": v.get("resolutions") or [],
                "aspect_ratios": v.get("ratios") or [],
                "durations": v.get("durations") or [],
                "duration_as_string": bool(v.get("durationAsString")),
                "image_field": v.get("imageField"),
                "image_field_is_list": bool(v.get("imageArray")),
                "max_images": v.get("maxImages") or 0,
                "video_field": v.get("videoField"),
                "max_videos": v.get("maxVideos") or 0,
                "first_frame_field": v.get("firstFrameField"),
                "last_frame_field": v.get("lastFrameField"),
                "max_prompt": v.get("maxPrompt"),
                "idempotency_key": bool(v.get("idempotency")),
                "note": v.get("note"),
                "prices": [{k: p[k] for k in ("label", "unit", "resolution", "duration", "videoReference", "amount")
                            if p.get(k) is not None} for p in v.get("prices") or []],
            })
    return out


def example_body(m: dict) -> dict:
    """A valid request body with the first allowed value of every option (same rules as the runblob site)."""
    body: dict = {}
    if m["model"]:
        body["model"] = m["model"]
    body.update(m["fixed_fields"])
    body["prompt"] = "…"
    res = m["resolutions"][0] if m["resolutions"] else None
    if m["endpoint"] == "/v1/veo/generate" and m["model"]:
        body["model"] = m["model"] if res in (None, "standard") else f"{m['model']}_{res}"   # Veo: resolution in model
    elif m["resolution_field"] and res:
        body[m["resolution_field"]] = int(res) if str(res).isdigit() else res
    if m["aspect_ratios"]:
        body["aspect_ratio"] = m["aspect_ratios"][0]
    if m["durations"]:
        d = 5 if 5 in m["durations"] else m["durations"][0]
        body["duration"] = str(d) if m["duration_as_string"] else d
    if m["image_field"] and "image" in m["modes"]:
        url = "https://example.com/reference.jpg"
        body[m["image_field"]] = [url] if m["image_field_is_list"] else url
    body["callback_url"] = "https://your-app.com/webhooks/runblob"
    return body


def price_text(m: dict) -> str:
    parts = []
    for p in m["prices"]:
        if p.get("videoReference"):
            continue
        cond = " ".join(str(p[k]) + ("s" if k == "duration" else "") for k in ("resolution", "duration") if k in p)
        parts.append(f"${p.get('amount', '?')}/{'s' if p['unit'] == 'second' else 'run'}" + (f" {cond}" if cond else ""))
    return ", ".join(parts[:4]) + (" …" if len(parts) > 4 else "")


def show_one(m: dict) -> None:
    print(f"{m['name']}  ({m['id']}, {m['type']}, {m['vendor']})")
    print(f"  create   POST {m['endpoint']}   → task id field: {m['task_id_field']}")
    print(f"  status   GET  {m['status_endpoint']}")
    if m["model"]:
        print(f"  model    {m['model']}")
    for label, key in (("modes", "modes"), ("ratios", "aspect_ratios"), ("res", "resolutions"),
                       ("seconds", "durations")):
        if m[key]:
            print(f"  {label:<9}{', '.join(map(str, m[key]))}")
    if m["image_field"]:
        print(f"  images   {m['image_field']} ({'list' if m['image_field_is_list'] else 'one url'}, up to {m['max_images']})")
    if m["video_field"]:
        print(f"  videos   {m['video_field']} (up to {m['max_videos']}; separate per-second rate with video references)")
    if m["first_frame_field"]:
        print(f"  frames   {m['first_frame_field']} / {m['last_frame_field']}")
    print(f"  prompt   up to {m['max_prompt']} characters")
    print(f"  retries  {'send Idempotency-Key: a repeat returns the same task' if m['idempotency_key'] else 'no idempotency: check recent tasks before re-creating'}")
    print(f"  price    {price_text(m)}")
    if m["note"]:
        print(f"  note     {m['note']}")
    body = json.dumps(example_body(m), ensure_ascii=False, indent=2)
    print("\nRequest body:\n" + body)
    print(f"\ncurl -X POST {BASE}{m['endpoint']} \\\n  -H \"Authorization: Bearer $RUNBLOB_API_KEY\" \\\n"
          f"  -H 'Content-Type: application/json' \\\n" +
          ("  -H \"Idempotency-Key: $(uuidgen)\" \\\n" if m["idempotency_key"] else "") +
          f"  -d '{json.dumps(example_body(m), ensure_ascii=False)}'")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", nargs="?", help="model id from the list, e.g. magi/magi-2 (or just magi-2)")
    ap.add_argument("--type", choices=("image", "video"))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    models = normalize(fetch())
    if args.type:
        models = [m for m in models if m["type"] == args.type]
    if args.model:
        found = [m for m in models if m["id"] == args.model or m["id"].endswith("/" + args.model)]
        if not found:
            print(f"unknown model {args.model!r}; run without arguments to list them", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({**found[0], "example_body": example_body(found[0])}, ensure_ascii=False, indent=2))
        else:
            show_one(found[0])
        return 0
    if args.json:
        print(json.dumps(models, ensure_ascii=False, indent=2))
        return 0
    for m in models:
        print(f"{m['id']:<44} {m['type']:<6} POST {m['endpoint']:<32} {price_text(m)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
