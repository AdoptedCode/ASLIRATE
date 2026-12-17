// AsliRate on Cloudflare: this Worker starts the AsliRate container (the same Docker
// image as docker-compose.yml) and forwards every request to it.
// It makes no model call and holds no logic: the Flask app inside the container does
// everything, and the only model it calls is BharatGen Param 2 Embedding.
// The API key comes only from the Worker secret TRUERATE_API_KEY (set in the
// Cloudflare dashboard); it is passed to the container as an environment variable.
import { DurableObject } from "cloudflare:workers";

const PORT = 5000;
const SLEEP_AFTER_MS = 15 * 60 * 1000;    // the container sleeps after 15 minutes without requests
const READY_TRIES = 360;                   // up to ~5 minutes for a cold start (Param 2 warm-up)

// Settings copied from Worker variables into the container, when set.
const SETTINGS = [
  "TRUERATE_API_BASE", "TRUERATE_MODEL", "TRUERATE_AUTH_HEADER", "TRUERATE_AUTH_SCHEME",
  "TRUERATE_INPUT_MODE", "TRUERATE_BATCH_SIZE", "TRUERATE_WORKERS", "TRUERATE_TIMEOUT",
  "TRUERATE_MAX_RETRIES", "TRUERATE_RATE_LIMIT", "TRUERATE_CLASSIFY_THRESHOLD",
  "TRUERATE_TYPE_THRESHOLD", "TRUERATE_TRAP_THRESHOLD", "TRUERATE_PAGE_THRESHOLD",
  "GUNICORN_WORKERS",
];

export class AsliRateContainer extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    const container = ctx.container;
    if (container && container.running) {
      ctx.blockConcurrencyWhile(() => container.setInactivityTimeout(SLEEP_AFTER_MS));
    }
  }

  async fetch(request) {
    this.starting ??= this.startAndWait().finally(() => { this.starting = undefined; });
    await this.starting;
    const url = new URL(request.url);
    url.protocol = "http:";
    url.host = "container";
    const forwarded = new Request(url, request);
    forwarded.headers.delete("host");
    return this.ctx.container.getTcpPort(PORT).fetch(forwarded);
  }

  async startAndWait() {
    const container = this.ctx.container;
    if (!container.running) {
      if (!this.env.TRUERATE_API_KEY) throw new Error("missing_key");
      const env = { TRUERATE_API_KEY: this.env.TRUERATE_API_KEY, TRUERATE_BEHIND_PROXY: "1", PORT: String(PORT) };
      for (const name of SETTINGS) {
        const value = this.env[name];
        if (value !== undefined && value !== null && String(value) !== "") env[name] = String(value);
      }
      container.start({
        image: container.images.base,
        instance: this.env.CONTAINER_INSTANCE || "standard-1",
        enableInternet: true,              // needed to reach the Param 2 API and pasted links
        env,
      });
    }
    await container.setInactivityTimeout(SLEEP_AFTER_MS);
    const port = container.getTcpPort(PORT);
    for (let i = 0; i < READY_TRIES; i++) {
      try {
        const res = await port.fetch("http://container/api/health", { signal: AbortSignal.timeout(2000) });
        if (res.body) await res.body.cancel();
        if (res.ok) return;
      } catch (e) {
        // not listening yet
      }
      await scheduler.wait(500);
    }
    throw new Error("not_ready");
  }
}

const STARTING = "AsliRate is starting up (this takes about a minute after a quiet period). " +
                 "Please reload this page shortly.";

export default {
  async fetch(request, env) {
    try {
      // One container serves everyone; it scales up its own gunicorn workers.
      return await env.ASLIRATE.getByName("main").fetch(request);
    } catch (e) {
      const missing = String(e && e.message).includes("missing_key");
      return new Response(missing ? "AsliRate is not configured yet: the TRUERATE_API_KEY secret is missing." : STARTING,
        { status: 503, headers: { "content-type": "text/plain; charset=utf-8", "retry-after": "30" } });
    }
  },
};
