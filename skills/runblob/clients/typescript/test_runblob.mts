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
