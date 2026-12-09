const JSON_HEADERS = {
  "content-type": "application/json; charset=utf-8",
  "cache-control": "no-store",
  "x-content-type-options": "nosniff",
};

function json(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: JSON_HEADERS });
}

function securityHeaders(response) {
  const headers = new Headers(response.headers);
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
  headers.set("X-Frame-Options", "DENY");
  headers.set("Permissions-Policy", "camera=(), microphone=(), geolocation=()");
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

function validateDestination(value) {
  if (typeof value !== "string" || !value.trim()) return { error: "A destination URL is required." };
  if (value.length > 2048) return { error: "The URL must be 2,048 characters or fewer." };

  let url;
  try {
    url = new URL(value.trim());
  } catch {
    return { error: "Enter a valid URL, including its domain." };
  }

  if (url.protocol !== "https:" && url.protocol !== "http:") {
    return { error: "Only HTTP and HTTPS destinations are allowed." };
  }
  if (url.username || url.password) return { error: "URLs containing embedded credentials are not allowed." };

  const host = url.hostname.toLowerCase();
  if (host === "localhost" || host.endsWith(".localhost") || host.endsWith(".local")) {
    return { error: "Local network destinations are not allowed." };
  }
  return { url: url.href };
}

async function hashIp(ip, day) {
  const bytes = new TextEncoder().encode((ip || "unknown") + ":" + day);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function makeSlug(length = 8) {
  const alphabet = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
  const bytes = crypto.getRandomValues(new Uint8Array(length));
  return [...bytes].map((b) => alphabet[b % alphabet.length]).join("");
}

async function createLink(request, env) {
  let body;
  try {
    body = await request.json();
  } catch {
    return json({ error: "Request body must be valid JSON." }, 400);
  }

  const checked = validateDestination(body?.url);
  if (checked.error) return json({ error: checked.error }, 400);

  const day = new Date().toISOString().slice(0, 10);
  const ipHash = await hashIp(request.headers.get("CF-Connecting-IP"), day);
  const quota = await env.DB.prepare(
    "INSERT INTO rate_limits (ip_hash, day, request_count) VALUES (?, ?, 1) " +
    "ON CONFLICT(ip_hash, day) DO UPDATE SET request_count = request_count + 1 " +
    "RETURNING request_count"
  ).bind(ipHash, day).first("request_count");

  if (quota > 30) {
    return json({ error: "Daily creation limit reached. Please try again tomorrow." }, 429);
  }

  for (let attempt = 0; attempt < 5; attempt++) {
    const slug = makeSlug();
    try {
      const createdAt = Math.floor(Date.now() / 1000);
      await env.DB.prepare(
        "INSERT INTO links (slug, destination_url, created_at, status) VALUES (?, ?, ?, 'active')"
      ).bind(slug, checked.url, createdAt).run();

      const origin = new URL(request.url).origin;
      return json({
        slug,
        shortUrl: origin + "/" + slug,
        destinationUrl: checked.url,
        createdAt: new Date(createdAt * 1000).toISOString(),
      }, 201);
    } catch (error) {
      if (attempt === 4) {
        console.error(JSON.stringify({ message: "Unable to create short link", error: error instanceof Error ? error.message : String(error) }));
        return json({ error: "The link could not be created. Please try again." }, 500);
      }
    }
  }
  return json({ error: "The link could not be created." }, 500);
}

async function getLinkStats(slug, env) {
  const link = await env.DB.prepare(
    "SELECT slug, created_at, click_count, status, expires_at FROM links WHERE slug = ?"
  ).bind(slug).first();

  if (!link) return json({ error: "Link not found." }, 404);
  return json({
    slug: link.slug,
    createdAt: new Date(link.created_at * 1000).toISOString(),
    clicks: link.click_count,
    status: link.status,
    expiresAt: link.expires_at ? new Date(link.expires_at * 1000).toISOString() : null,
  });
}

async function redirect(slug, env) {
  const link = await env.DB.prepare(
    "SELECT destination_url, status, expires_at FROM links WHERE slug = ?"
  ).bind(slug).first();

  if (!link || link.status !== "active") {
    return new Response("This short link is unavailable.", { status: 404, headers: { "content-type": "text/plain; charset=utf-8" } });
  }
  if (link.expires_at && link.expires_at <= Math.floor(Date.now() / 1000)) {
    return new Response("This short link has expired.", { status: 410, headers: { "content-type": "text/plain; charset=utf-8" } });
  }

  await env.DB.prepare("UPDATE links SET click_count = click_count + 1 WHERE slug = ?").bind(slug).run();
  return new Response(null, {
    status: 302,
    headers: {
      location: link.destination_url,
      "cache-control": "no-store",
      "referrer-policy": "no-referrer",
    },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (url.pathname === "/api/health" && request.method === "GET") {
        await env.DB.prepare("SELECT 1").first();
        return json({ ok: true, service: "B3links API" });
      }

      if (url.pathname === "/api/links" && request.method === "POST") {
        return createLink(request, env);
      }

      const statsMatch = url.pathname.match(/^\/api\/links\/([A-Za-z0-9]{8})$/);
      if (statsMatch && request.method === "GET") {
        return getLinkStats(statsMatch[1], env);
      }

      const slugMatch = url.pathname.match(/^\/([A-Za-z0-9]{8})$/);
      if (slugMatch && (request.method === "GET" || request.method === "HEAD")) {
        return redirect(slugMatch[1], env);
      }

      if (url.pathname.startsWith("/api/")) return json({ error: "API route not found." }, 404);
      if (env.ASSETS) return securityHeaders(await env.ASSETS.fetch(request));
      return new Response("B3links is running. Configure the static assets binding.", { status: 404 });
    } catch (error) {
      console.error(JSON.stringify({ message: "Request failed", error: error instanceof Error ? error.message : String(error), path: url.pathname }));
      if (url.pathname.startsWith("/api/")) return json({ error: "Unexpected server error." }, 500);
      return new Response("Something went wrong.", { status: 500 });
    }
  },
};
