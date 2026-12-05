import { Runblob, OutcomeUnknown } from "./runblob.ts";
const mk = (fn: (n: number) => Response | Promise<Response>) => { let n = 0; const c = new Runblob({ apiKey: "sk-x", maxRetries: 3,
  fetch: (async () => fn(++n)) as any }); return { c, calls: () => n }; };
const ok = (b: any) => new Response(JSON.stringify(b), { status: 201, headers: { "content-type": "application/json" } });
const err = (s: number) => new Response(JSON.stringify({ detail: "x" }), { status: s });
const timeout = () => { const e: any = new Error("timeout"); e.name = "TimeoutError"; throw e; };
const refused = () => { const e: any = new TypeError("fetch failed"); e.cause = { code: "ECONNREFUSED" }; throw e; };
let r = mk(() => timeout()); try { await r.c.create("kling-video", { prompt: "x" }); throw 1 } catch (e) { if (!(e instanceof OutcomeUnknown) || r.calls() !== 1) throw new Error("kling timeout retried"); }
r = mk(() => err(502)); try { await r.c.create("kling-video", { prompt: "x" }); throw 1 } catch (e) { if (!(e instanceof OutcomeUnknown) || r.calls() !== 1) throw new Error("kling 502 retried"); }
r = mk((n) => n === 1 ? refused() : n === 2 ? err(429) : n === 3 ? err(503) : ok({ generation_id: "g-1" }));
if ((await r.c.create("kling-video", { prompt: "x" })).id !== "g-1" || r.calls() !== 4) throw new Error("safe retries broken");
r = mk((n) => n < 3 ? timeout() : ok({ task_uuid: "t-1" }));
if ((await r.c.create("nano-banana", { prompt: "x" })).id !== "t-1" || r.calls() !== 3) throw new Error("nano banana retry broken");
console.log("ts retry tests: OK");

// Seedance / MAGI: nested output, error.code, image_urls, catalog routing for unknown families
{
  const { Runblob: RB, ContentRejected, ServiceUnavailable, InvalidRequest, parseWebhook } = await import("./runblob.ts");
  const json = (b: any, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "content-type": "application/json" } });
  const sent: any[] = [];
  const c = new RB({ apiKey: "sk-x", fetch: (async (url: string, init: any) => {
    const path = new URL(url).pathname;
    if (init.method === "POST") { sent.push([path, JSON.parse(init.body), init.headers["Idempotency-Key"]]); return json(path.includes("brand") ? { generation_id: "g9" } : { task_uuid: "m1" }, 201); }
    if (path === "/v1/data/models/api") return json({ models: [{ slug: "brand-new", category: "video", variants: [
      { id: "v1", endpoint: "/v1/brand/generate", pollEndpoint: "/v1/brand/generations/{generation_id}", idempotency: true }] }] });
    if (path === "/v1/brand/generations/g9") return json({ status: "completed", video_url: "https://cdn/g9.mp4" });
    if (path === "/v1/magi/generations/m1") return json({ status: "completed", output: { video_urls: ["https://cdn/m1.mp4"] }, error: null });
    if (path === "/v1/seedance/generations/m1") return json({ status: "failed", output: null, error: { code: globalThis.__code, message: "m" } });
    throw new Error("unexpected " + path);
  }) as any });

  const r: any = await c.generateVideo("fox", { family: "magi", duration: 6, imageUrl: "https://x/a.png", wait: true });
  if (r.url !== "https://cdn/m1.mp4") throw new Error("magi nested output");
  const [p, body, key] = sent[0];
  if (p !== "/v1/magi/generate" || body.model !== "magi-2" || body.image_urls?.[0] !== "https://x/a.png" || body.image_url || !key)
    throw new Error("magi body " + JSON.stringify(body));

  for (const [code, cls] of [["CONTENT_REJECTED", ContentRejected], ["SERVICE_UNAVAILABLE", ServiceUnavailable]] as const) {
    (globalThis as any).__code = code;
    try { await c.generateVideo("x", { family: "seedance", wait: true }); throw new Error("no throw"); }
    catch (e) { if (!(e instanceof cls)) throw new Error(`seedance ${code} → ${(e as Error).name}`); }
  }

  const g: any = await c.generateVideo("x", { family: "brand-new", model: "v1", wait: true });
  if (g.url !== "https://cdn/g9.mp4" || g.task.id !== "g9") throw new Error("catalog routing");
  try { await c.create("does-not-exist", { prompt: "x" }); throw new Error("no throw"); }
  catch (e) { if (!(e instanceof InvalidRequest)) throw e; }

  const w = parseWebhook({ task_uuid: "m2", status: "failed", output: null, error: { code: "CONTENT_REJECTED" } });
  if (w.errorCode !== "CONTENT_REJECTED") throw new Error("webhook error.code");
  const w2 = parseWebhook({ task_uuid: "m1", status: "completed", output: { video_urls: ["https://cdn/m1.mp4"] } });
  if (w2.urls[0] !== "https://cdn/m1.mp4") throw new Error("webhook nested output");
  // Veo: generation_id, error.message
  const veo = new RB({ apiKey: "sk-x", fetch: (async (url: string, init: any) => {
    if (init?.method === "POST") { sent.push({ url, body: JSON.parse(init.body) }); return json({ generation_id: "v1", status: "pending" }, 201); }
    return json({ generation_id: "v1", status: "failed", video_url: null, error: { message: "CONTENT_POLICY_VIOLATION", details: {} } });
  }) as any });
  try { await veo.generateVideo("sunset", { family: "veo", wait: true }); throw new Error("veo should fail"); }
  catch (e) { if (!(e instanceof ContentRejected)) throw e; }
  const vb = sent.at(-1);
  if (!String(vb.url).endsWith("/v1/veo/generate") || vb.body.model !== "veo_3_fast") throw new Error("veo route/model");
  console.log("ts seedance/magi/catalog tests: OK");
}
