// Cloudflare Worker in front of the React site.
//
//  /api/*    -> forwarded to the Flask API on Cloud Run
//  /photo/*  -> forwarded too, and kept in Cloudflare's cache (photos never change),
//               which saves Cloud Run's free 1 GiB of outbound data
//  /plant/*  -> the React page, with share-preview tags (og:title, og:image) filled in,
//               so a family link looks good when shared in a chat app
//  anything else -> the React files (free, unlimited static asset requests)
//
// Only the routes in wrangler.jsonc "run_worker_first" run this code; those count
// toward the free plan's 100,000 Worker requests a day.

interface Env {
  ASSETS: Fetcher;
  API_ORIGIN: string; // e.g. https://plant-swap-web-abc123-uc.a.run.app (wrangler.jsonc "vars")
}

const PHOTO_CACHE_SECONDS = 60 * 60 * 24 * 365;

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/api/")) return forward(request, env);
    if (url.pathname.startsWith("/photo/")) return photo(request, env, ctx);
    if (url.pathname.startsWith("/plant/")) return plantPage(request, env, url);
    return env.ASSETS.fetch(request);
  },
} satisfies ExportedHandler<Env>;

function apiUrl(env: Env, url: URL): string {
  return env.API_ORIGIN.replace(/\/$/, "") + url.pathname + url.search;
}

async function forward(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.set("X-Forwarded-Host", url.host); // so Flask builds links for this site, not run.app
  headers.set("X-Forwarded-Proto", "https");
  return fetch(apiUrl(env, url), {
    method: request.method,
    headers,
    body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body,
    redirect: "manual",
  });
}

async function photo(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
  if (request.method !== "GET") return new Response("Method not allowed", { status: 405 });
  const cache = caches.default;
  const cached = await cache.match(request);
  if (cached) return cached;
  const res = await forward(request, env);
  if (res.ok) {
    const copy = new Response(res.body, res);
    copy.headers.set("Cache-Control", `public, max-age=${PHOTO_CACHE_SECONDS}, immutable`);
    ctx.waitUntil(cache.put(request, copy.clone()));
    return copy;
  }
  return res;
}

interface PlantResponse {
  plant: { name: string; homes: number; neighborhoods: number; maxGeneration: number };
  coverPhoto: string;
}

async function plantPage(request: Request, env: Env, url: URL): Promise<Response> {
  const page = await env.ASSETS.fetch(new Request(new URL("/", url), request));
  const id = url.pathname.split("/")[2] ?? "";
  let info: PlantResponse | null = null;
  try {
    const res = await fetch(`${env.API_ORIGIN.replace(/\/$/, "")}/api/plants/${encodeURIComponent(id)}`);
    if (res.ok) info = (await res.json()) as PlantResponse;
  } catch {
    // Without the API the page still loads; it just has no rich preview.
  }
  if (!info) return page;

  const name = info.plant.name || "A plant";
  const title = `${name} has grown in ${info.plant.homes} home${info.plant.homes === 1 ? "" : "s"}`;
  const description = `${info.plant.neighborhoods} neighborhoods, ${info.plant.maxGeneration} generations, passed from neighbor to neighbor on the plant & seed swap board.`;
  const tags: Record<string, string> = {
    "og:type": "website",
    "og:title": title,
    "og:description": description,
    "og:url": url.origin + url.pathname,
  };
  if (info.coverPhoto) tags["og:image"] = url.origin + info.coverPhoto;

  return new HTMLRewriter()
    .on("title", { element: (el) => { el.setInnerContent(`${title} · Plant & seed swap`); } })
    .on("head", {
      element(el) {
        for (const [property, content] of Object.entries(tags)) {
          el.append(`<meta property="${escapeAttr(property)}" content="${escapeAttr(content)}">`, { html: true });
        }
        el.append(`<meta name="twitter:card" content="${info!.coverPhoto ? "summary_large_image" : "summary"}">`, { html: true });
      },
    })
    .transform(page);
}

function escapeAttr(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/'/g, "&#39;");
}
