// Proxy do chat do Joca: guarda a chave do Gemini no servidor (Cloudflare Worker)
// e repassa as chamadas do site sem expor a chave no navegador.
//
// Deploy:
//   npx wrangler secret put GEMINI_API_KEY
//   npx wrangler deploy
//
// Variáveis opcionais:
//   ALLOWED_ORIGINS = "https://gabrielbabo1.github.io,http://127.0.0.1:8765,http://localhost:8765"
//   GEMINI_MODEL    = "gemini-3.6-flash"

const DEFAULT_ALLOWED = [
  "https://gabrielbabo1.github.io",
  "http://127.0.0.1:8765",
  "http://localhost:8765",
];

function json(obj, status, headers) {
  return new Response(JSON.stringify(obj), { status, headers });
}

export default {
  async fetch(request, env) {
    const allowed = String(env.ALLOWED_ORIGINS || DEFAULT_ALLOWED.join(","))
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const origin = request.headers.get("Origin") || "";
    const headers = {
      "Access-Control-Allow-Origin": allowed.includes(origin) ? origin : allowed[0],
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Access-Control-Max-Age": "86400",
      "Vary": "Origin",
      "Content-Type": "application/json; charset=utf-8",
    };

    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers });
    if (request.method !== "POST") return json({ error: { message: "Use POST." } }, 405, headers);
    if (!allowed.includes(origin)) return json({ error: { message: "Origem nao permitida." } }, 403, headers);
    if (!env.GEMINI_API_KEY) {
      return json({ error: { message: "Servidor sem GEMINI_API_KEY configurada." } }, 500, headers);
    }

    const url = new URL(request.url);
    const model = url.searchParams.get("model") || env.GEMINI_MODEL || "gemini-3.6-flash";
    if (!/^[a-zA-Z0-9._-]+$/.test(model)) {
      return json({ error: { message: "Modelo invalido." } }, 400, headers);
    }

    const bodyText = await request.text();
    if (bodyText.length > 60000) {
      return json({ error: { message: "Mensagem muito grande." } }, 413, headers);
    }
    try {
      JSON.parse(bodyText);
    } catch (e) {
      return json({ error: { message: "JSON invalido." } }, 400, headers);
    }

    const upstream = await fetch(
      "https://generativelanguage.googleapis.com/v1beta/models/" +
        encodeURIComponent(model) +
        ":generateContent",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-goog-api-key": env.GEMINI_API_KEY,
        },
        body: bodyText,
      }
    );
    const data = await upstream.text();
    return new Response(data, { status: upstream.status, headers });
  },
};
