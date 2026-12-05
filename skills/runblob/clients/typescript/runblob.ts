/**
 * Runblob client for TypeScript / JavaScript (Node 18+, Bun, Deno, edge runtimes). One file, no deps.
 *
 *   const rb = new Runblob();                                   // RUNBLOB_API_KEY from env
 *   const img = await rb.generateImage("A red fox in snow", { model: "pro", quality: "2k" });
 *   console.log(img.url);
 *
 * Features: retries with exponential backoff + jitter (network errors, 429, 5xx), idempotency keys
 * (a retry never creates a second paid task), per-request timeouts, waiting with sensible per-model
 * limits, bounded-concurrency batches, typed errors, webhook parsing.
 */

export const DEFAULT_BASE_URL = "https://platform.runblob.io";

type Kind = "image" | "video";
interface Route { create: string; status: string; idField: string; kind: Kind; idempotent?: boolean }

export const ROUTES = {
  // idempotent: the API honours Idempotency-Key, so a repeated create returns the same task
  "nano-banana": { create: "/v1/gemini/generate", status: "/v1/gemini/generations/{id}", idField: "task_uuid", kind: "image", idempotent: true },
  "chatgpt-image": { create: "/v1/chatgpt-images/generate", status: "/v1/chatgpt-images/generations/{id}", idField: "task_uuid", kind: "image" },
  "kling-image": { create: "/v1/kling/image/generate", status: "/v1/kling/image/generations/{id}", idField: "generation_id", kind: "image" },
  "kling-o1-photo": { create: "/v1/kling/o1-photo/generate", status: "/v1/kling/o1-photo/generations/{id}", idField: "generation_id", kind: "image" },
  "kling-o3-photo": { create: "/v1/kling/o3-photo/generate", status: "/v1/kling/o3-photo/generations/{id}", idField: "generation_id", kind: "image" },
  "kling-video": { create: "/v1/kling/generate", status: "/v1/kling/generations/{id}", idField: "generation_id", kind: "video" },
  "kling-o1-video": { create: "/v1/kling/o1-video/generate", status: "/v1/kling/o1-video/generations/{id}", idField: "generation_id", kind: "video" },
  "kling-o3-video": { create: "/v1/kling/o3-video/generate", status: "/v1/kling/o3-video/generations/{id}", idField: "generation_id", kind: "video" },
  "seedance": { create: "/v1/seedance/generate", status: "/v1/seedance/generations/{id}", idField: "task_uuid", kind: "video", idempotent: true },
  "magi": { create: "/v1/magi/generate", status: "/v1/magi/generations/{id}", idField: "task_uuid", kind: "video", idempotent: true },
  "veo": { create: "/v1/veo/generate", status: "/v1/veo/generations/{id}", idField: "generation_id", kind: "video" },
} as const satisfies Record<string, Route>;
/** A built-in family, or any newer catalog slug (its endpoints are read from the live catalog on first use). */
export type Family = keyof typeof ROUTES | (string & {});

/** Model sent when generateVideo() is called without one. */
export const DEFAULT_VIDEO_MODEL: Record<string, string> = {
  "kling-video": "kling_2.5_turbo", seedance: "seedance-2.0-mini", magi: "magi-2", veo: "veo_3_fast",
};
/** These families take reference images as `image_urls` (a list) instead of Kling's `image_url`. */
const IMAGE_URLS_FAMILIES = new Set(["seedance", "magi"]);

/** Route of a family the client does not know yet, from GET /v1/data/models/api. */
export function routeFromCatalog(models: any[], family: string): Route {
  for (const fam of models ?? []) {
    if (fam?.slug !== family) continue;
    for (const v of fam.variants ?? []) {
      const m = typeof v.pollEndpoint === "string" ? /\{([^}]+)\}/.exec(v.pollEndpoint) : null;
      if (v.endpoint && m) {
        return { create: v.endpoint, status: v.pollEndpoint.replace(m[0], "{id}"), idField: m[1],
                 kind: fam.category === "image" ? "image" : "video", idempotent: v.idempotency === true };
      }
    }
  }
  throw new InvalidRequest(`unknown model family "${family}"; see models() for the catalog`);
}

const DEFAULT_WAIT_MS: Record<Kind, number> = { image: 6 * 60_000, video: 45 * 60_000 };
const POLL_MAX_MS: Record<Kind, number> = { image: 5_000, video: 20_000 };

// ── errors ──────────────────────────────────────────────────────────────────────────────────────

export class RunblobError extends Error {
  readonly retryable: boolean = false;
  readonly code?: string;
  readonly status?: number;
  readonly taskId?: string;
  constructor(message: string, code?: string, status?: number, taskId?: string) {
    super(message);
    this.name = new.target.name;
    this.code = code;
    this.status = status;
    this.taskId = taskId;
  }
}
export class AuthError extends RunblobError {}
export class InsufficientBalance extends RunblobError {}
export class ContentRejected extends RunblobError {}   // change prompt/references; same input fails again
export class InvalidInput extends RunblobError {}      // unreachable / unsupported reference
export class InvalidRequest extends RunblobError {}
export class RateLimited extends RunblobError { override readonly retryable = true; }
export class GenerationFailed extends RunblobError { override readonly retryable = true; } // refunded
export class ServiceUnavailable extends RunblobError { override readonly retryable = true; }
/** A create may have reached runblob but no answer came back (timeout, dropped connection, 5xx). For models without
 * idempotency a blind retry could start a second paid task: check your recent tasks before creating it again. */
export class OutcomeUnknown extends RunblobError {}
/** Still running on Runblob: keep the id and check later — do not create a new task. */
export class TaskTimeout extends RunblobError {}

const CONTENT = new Set(["MODERATION_FAILED", "CONTENT_POLICY_VIOLATION", "SENSITIVE_CONTENT", "COPYRIGHT_RESTRICTED",
  "OPENAI_DECLINED", "NO_CHARACTER_IN_IMAGE", "NO_CHARACTER_IN_VIDEO", "CONTENT_REJECTED"]);
const INPUT = new Set(["URL_UNAVAILABLE", "IMAGE_INACCESSIBLE", "INVALID_IMAGE", "UNSUPPORTED_IMAGE_FORMAT",
  "UNSUPPORTED_FILE_TYPE", "IMAGE_TOO_LARGE", "FILE_TOO_LARGE", "INVALID_IMAGE_RATIO", "INVALID_MEDIA"]);

function taskError(code: string | null | undefined, taskId: string): RunblobError {
  const c = (code || "TASK_FAILED").toUpperCase();
  if (CONTENT.has(c)) return new ContentRejected(`declined by content policy (${c})`, c, undefined, taskId);
  if (INPUT.has(c)) return new InvalidInput(`reference file could not be used (${c})`, c, undefined, taskId);
  if (c === "INVALID_VIDEO_DURATION" || c === "INVALID_REQUEST") return new InvalidRequest(c, c, undefined, taskId);
  if (c === "SERVICE_UNAVAILABLE" || c === "RATE_LIMITED")
    return new ServiceUnavailable(`temporarily unavailable (${c}); refunded, retry later`, c, undefined, taskId);
  return new GenerationFailed(`generation failed (${c}); refunded`, c, undefined, taskId);
}

async function httpError(res: Response): Promise<RunblobError> {
  let code: string | undefined;
  try {
    const detail = (await res.json())?.detail;
    code = typeof detail === "string" ? detail : detail?.code;
  } catch { /* not JSON */ }
  const msg = `HTTP ${res.status}: ${code ?? res.statusText}`;
  if (res.status === 401 || res.status === 403) return new AuthError(msg, code, res.status);
  if (res.status === 402 || code === "INSUFFICIENT_CREDITS") return new InsufficientBalance(msg, code, res.status);
  if (res.status === 429) return new RateLimited(msg, code, res.status);
  if ([400, 409, 413, 422].includes(res.status)) return new InvalidRequest(msg, code, res.status);
  if (res.status >= 500) return new ServiceUnavailable(msg, code, res.status);
  return new RunblobError(msg, code, res.status);
}

// ── results ─────────────────────────────────────────────────────────────────────────────────────

export interface Task { id: string; family: Family; status: string; kind: Kind }
export interface Result { task: Task; urls: string[]; url: string }

function urlsOf(data: Record<string, any>, kind: Kind): string[] {
  const keys = kind === "video" ? ["video_url", "video_urls"] : ["result_image_url", "image_url", "image_urls"];
  const nested: Record<string, unknown> = data.output && typeof data.output === "object" ? data.output : {};  // Seedance, MAGI
  const out: string[] = [];
  for (const k of keys) {
    const v = data[k] ?? nested[k];
    for (const u of Array.isArray(v) ? v : [v]) if (typeof u === "string" && u && !out.includes(u)) out.push(u);
  }
  return out;
}

/** Public error code of a failed task: `message` (most products) or `error.code` (Seedance, MAGI). */
/** `message` (most products), `error.code` (Seedance, MAGI) or `error.message` (Veo). */
const errorCode = (data: Record<string, any>): string | null =>
  data.message ?? data.error?.code ?? data.error?.message ?? null;

/** Webhook body → normalized event (works for every Runblob product). */
export function parseWebhook(body: Record<string, any>) {
  const out = body.output && typeof body.output === "object" ? body.output : {};
  const video = ["video_url", "video_urls"].some((k) => k in body || k in out);
  return { taskId: (body.task_uuid ?? body.generation_id ?? "") as string, status: body.status as string,
           urls: urlsOf(body, video ? "video" : "image"), errorCode: errorCode(body) };
}

// Network errors raised before the request left this machine: always safe to retry.
const NOT_SENT = new Set(["ECONNREFUSED", "ENOTFOUND", "EAI_AGAIN", "EHOSTUNREACH", "ENETUNREACH"]);
const notSent = (e: unknown) => NOT_SENT.has((e as any)?.cause?.code ?? (e as any)?.code);

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const backoff = (attempt: number) => Math.min(20_000, 500 * 2 ** attempt) * (0.5 + Math.random() / 2);
const newKey = () => globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;

// ── client ──────────────────────────────────────────────────────────────────────────────────────

export interface ClientOptions { apiKey?: string; baseUrl?: string; timeoutMs?: number; maxRetries?: number; fetch?: typeof fetch }

export interface ImageOptions {
  model?: string; quality?: string; aspectRatio?: string; images?: string[]; callbackUrl?: string;
  idempotencyKey?: string; wait?: boolean; timeoutMs?: number; extra?: Record<string, unknown>;
}

/** Kling by default; family "seedance" / "magi" for those models. `extra` goes into the body as given
 * (image_urls, video_urls, audio_urls, elements, resolution, generate_audio…). */
export interface VideoOptions {
  model?: string; family?: Family; duration?: number | string; aspectRatio?: string; imageUrl?: string;
  callbackUrl?: string; idempotencyKey?: string; wait?: boolean; timeoutMs?: number; extra?: Record<string, unknown>;
}

export class Runblob {
  private readonly key: string;
  private readonly base: string;
  private readonly timeoutMs: number;
  private readonly maxRetries: number;
  private readonly fetchImpl: typeof fetch;

  constructor(opts: ClientOptions = {}) {
    const key = opts.apiKey ?? (globalThis as any).process?.env?.RUNBLOB_API_KEY;
    if (!key) throw new AuthError("Set RUNBLOB_API_KEY or pass apiKey");
    this.key = key;
    this.base = (opts.baseUrl ?? DEFAULT_BASE_URL).replace(/\/$/, "");
    this.timeoutMs = opts.timeoutMs ?? 30_000;
    this.maxRetries = opts.maxRetries ?? 3;
    this.fetchImpl = opts.fetch ?? fetch;
  }

  /** replaySafe=false (create on a model without idempotency): retry only when the request surely did not start a
   * task — the connection was never made, 429 or 503 — and throw OutcomeUnknown otherwise. */
  private async request<T = any>(method: string, path: string, body?: unknown, headers: Record<string, string> = {},
                                 replaySafe = true): Promise<T> {
    for (let attempt = 0; ; attempt++) {
      let res: Response;
      try {
        res = await this.fetchImpl(this.base + path, {
          method,
          headers: { Authorization: `Bearer ${this.key}`, ...(body ? { "Content-Type": "application/json" } : {}), ...headers },
          body: body ? JSON.stringify(body) : undefined,
          signal: AbortSignal.timeout(this.timeoutMs),
        });
      } catch (e) {
        if (!replaySafe && !notSent(e)) {
          throw new OutcomeUnknown(`no answer to the create request (${(e as Error).name}); check your recent tasks before retrying`);
        }
        if (attempt >= this.maxRetries) throw new ServiceUnavailable(`network error: ${(e as Error).name}`);
        await sleep(backoff(attempt));
        continue;
      }
      if (res.ok) return (await res.json()) as T;
      const err = await httpError(res);
      if (!replaySafe && res.status >= 500 && res.status !== 503) {
        throw new OutcomeUnknown(`${err.message}: the task may have been created; check your recent tasks before retrying`,
          err.code, err.status);
      }
      if (err.retryable && attempt < this.maxRetries) {
        await sleep(Number(res.headers.get("retry-after")) * 1000 || backoff(attempt));
        continue;
      }
      throw err;
    }
  }

  balance = async () => Number((await this.request<{ balance: string }>("GET", "/v1/data/api-balance")).balance);
  models = async () => (await this.request<{ models: unknown[] }>("GET", "/v1/data/models/api")).models;
  /** Free: { risk: "low" | "medium" | "high", flags } — run before risky paid requests. */
  checkPrompt = (prompt = "", images: string[] = []) =>
    this.request<{ risk: "low" | "medium" | "high"; flags: unknown[] }>("POST", "/v1/gemini/prompt-check", { prompt, images });
  diagnostics = (hours = 24) => this.request("GET", `/v1/data/diagnostics?hours=${hours}`);

  private readonly routes = new Map<string, Route>(Object.entries(ROUTES));

  /** Endpoints of a model family: built in, or read once from the live catalog for newer families. */
  async route(family: Family): Promise<Route> {
    let r = this.routes.get(family);
    if (!r) { r = routeFromCatalog(await this.models() as any[], family); this.routes.set(family, r); }
    return r;
  }

  /** Start a task. The same idempotencyKey on retry returns the same task (Nano Banana, Seedance, MAGI). */
  async create(family: Family, body: Record<string, unknown>, idempotencyKey = newKey()): Promise<Task> {
    const route = await this.route(family);
    const data = await this.request<Record<string, any>>("POST", route.create, body, { "Idempotency-Key": idempotencyKey },
      route.idempotent === true);
    return { id: data[route.idField], family, status: data.status ?? "pending", kind: route.kind };
  }

  /** Result if finished, null if still running; throws the task's error if it failed. */
  async get(task: Task): Promise<Result | null> {
    const data = await this.request<Record<string, any>>("GET", (await this.route(task.family)).status.replace("{id}", task.id));
    task.status = data.status ?? task.status;
    if (task.status === "completed") { const urls = urlsOf(data, task.kind); return { task, urls, url: urls[0] }; }
    if (task.status === "failed") throw taskError(errorCode(data), task.id);
    return null;
  }

  async wait(task: Task, timeoutMs = DEFAULT_WAIT_MS[task.kind]): Promise<Result> {
    const deadline = Date.now() + timeoutMs;
    let delay = task.kind === "image" ? 2_000 : 10_000;
    for (;;) {
      const r = await this.get(task);
      if (r) return r;
      if (Date.now() >= deadline) throw new TaskTimeout(`task ${task.id} still ${task.status}; check it later`, undefined, undefined, task.id);
      await sleep(delay);
      delay = Math.min(POLL_MAX_MS[task.kind], delay * 1.5);
    }
  }

  async generateImage(prompt: string, o: ImageOptions & { wait: false }): Promise<Task>;
  async generateImage(prompt: string, o?: ImageOptions): Promise<Result>;
  async generateImage(prompt: string, o: ImageOptions = {}): Promise<Result | Task> {
    const model = o.model ?? "v2_lite";
    const family: Family = model.startsWith("chatgpt-") ? "chatgpt-image" : model.startsWith("kling-image") ? "kling-image" : "nano-banana";
    const body: Record<string, unknown> = { prompt, model };
    if (family === "nano-banana") {
      body.quality = o.quality ?? "standard"; body.aspect_ratio = o.aspectRatio ?? "auto";
      if (o.images?.length) body.images = o.images;
    } else if (family === "chatgpt-image") {
      body.quality = o.quality ?? "sunburst";
      if (o.aspectRatio && o.aspectRatio !== "auto") body.aspect_ratio = o.aspectRatio;   // omit = model chooses
      if (o.images?.length) body.images = o.images;
    } else {
      if (o.quality) body.img_resolution = o.quality;
      if (o.aspectRatio) body.aspect_ratio = o.aspectRatio;
      if (o.images?.length) body.images_url = o.images;
    }
    if (o.callbackUrl) body.callback_url = o.callbackUrl;
    Object.assign(body, o.extra);
    const task = await this.create(family, body, o.idempotencyKey);
    return o.wait === false ? task : this.wait(task, o.timeoutMs);
  }

  async generateVideo(prompt: string, o: VideoOptions = {}): Promise<Task | Result> {
    const family = o.family ?? "kling-video";
    const body: Record<string, unknown> = { prompt };
    const model = o.model ?? DEFAULT_VIDEO_MODEL[family];
    if (family !== "kling-o1-video" && model) body.model = model;
    if (o.duration !== undefined) body.duration = o.duration;
    if (o.aspectRatio) body.aspect_ratio = o.aspectRatio;
    if (o.imageUrl) {
      // Seedance 2.0 Mini names its reference list differently from every other Seedance / MAGI model.
      if (IMAGE_URLS_FAMILIES.has(family)) body[model === "seedance-2.0-mini" ? "reference_image_urls" : "image_urls"] = [o.imageUrl];
      else body.image_url = o.imageUrl;
    }
    if (o.callbackUrl) body.callback_url = o.callbackUrl;
    Object.assign(body, o.extra);
    const task = await this.create(family, body, o.idempotencyKey);
    return o.wait ? this.wait(task, o.timeoutMs) : task;
  }

  /** Many images with at most `concurrency` in flight; errors are returned in place, order kept. */
  async generateImages(prompts: string[], o: ImageOptions & { concurrency?: number } = {}): Promise<(Result | RunblobError)[]> {
    const out: (Result | RunblobError)[] = new Array(prompts.length);
    let next = 0;
    const worker = async () => {
      while (next < prompts.length) {
        const i = next++;
        try { out[i] = await this.generateImage(prompts[i], { ...o, wait: true }); }
        catch (e) { if (e instanceof RunblobError) out[i] = e; else throw e; }
      }
    };
    await Promise.all(Array.from({ length: Math.min(o.concurrency ?? 8, prompts.length) }, worker));
    return out;
  }
}
