"use strict";

// Pass only the casebook's documented routes and its own session cookie.
const routes = {
  GET: /^(session|model|cases|sources|cases\/ST-\d+\/timeline|v1\/cases\/ST-\d+\/timeline|v1\/corpus\/verses\/[A-Za-z0-9._-]+)$/,
  POST: /^(patient-checkin|register|signin|signout|profile|cases|lookup|candidates|safety\/check|drafting\/start|cases\/ST-\d+\/(decisions|followup|followups|outcomes|adverse-events|extract|reject|safety|consent|export|invite|checkin-token)|v1\/cases|v1\/ai\/extract|v1\/ai-proposals\/\d+\/review|v1\/cases\/ST-\d+\/(decisions|followups|outcomes|adverse-events))$/
};

module.exports = async function bridge(req, res) {
  res.setHeader("Cache-Control", "private, no-store");
  const fail = (status, error) => res.status(status).json({ error });
  const requestUrl = new URL(req.url, "https://localhost");
  const route = requestUrl.pathname === "/api/bridge"
    ? requestUrl.searchParams.get("route") : requestUrl.pathname.slice("/api/".length);
  if (!Object.hasOwn(routes, req.method) || !routes[req.method].test(route)) {
    return fail(404, "Unknown route.");
  }
  const session = req.headers.cookie?.match(/(?:^|;\s*)__Host-sandhi_session=([\w-]{43})(?:;|$)/);
  const issuesSession = route === "signin" || route === "register";
  if (!session && !issuesSession && route !== "signout" && route !== "patient-checkin") {
    return fail(401, "Please sign in.");
  }
  let body;
  if (req.method === "POST") {
    if (req.headers.origin !== "https://" + req.headers.host) {
      return fail(403, "Open SandhiTrack from its published address.");
    }
    if (req.headers["content-type"]?.split(";")[0].trim() !== "application/json" ||
        !req.body || typeof req.body !== "object" || Array.isArray(req.body)) {
      return fail(400, "Invalid form.");
    }
    body = JSON.stringify(req.body);
    if (Buffer.byteLength(body) > 32000) return fail(413, "Form is too large.");
  }

  const url = process.env.SANDHI_BACKEND_URL?.trim().replace(/\/$/, "");
  const key = process.env.SANDHI_BRIDGE_KEY?.trim();
  if (!/^https:\/\/[a-z0-9.-]+$/i.test(url) || !key || key.length < 32) {
    return fail(503, "The host needs to connect the SandhiTrack laptop.");
  }
  const headers = { Authorization: "Bearer " + key, "Content-Type": "application/json" };
  if (session) headers.Cookie = "sandhi_session=" + session[1];
  try {
    const result = await fetch(url + "/api/" + route, {
      method: req.method, headers, body, redirect: "error", signal: AbortSignal.timeout(route.endsWith("/extract") ? 9000 : 8000)
    });
    if (result.status === 503 && route.endsWith("/extract")) return fail(503, "Draft unavailable. Enter the visit manually.");
    const ctype = result.headers.get("content-type") || "";
    if (result.status >= 500 || (!ctype.startsWith("application/json") && !ctype.startsWith("text/csv"))) {
      return fail(503, "The laptop service is unavailable. Check the connection and try again.");
    }
    if (ctype.startsWith("text/csv")) {
      const csvText = await result.text();
      res.setHeader("Content-Type", "text/csv; charset=utf-8");
      const disp = result.headers.get("content-disposition");
      if (disp) res.setHeader("Content-Disposition", disp);
      return res.status(result.status).send(csvText);
    }
    const data = await result.json();
    if (result.ok && (issuesSession || route === "signout")) {
      const cookie = result.headers.get("set-cookie")?.match(/^sandhi_session=([\w-]*);/);
      if (!cookie || (issuesSession && cookie[1].length !== 43)) {
        return fail(502, "The sign-in session could not be verified.");
      }
      const age = route === "signout" ? 0 : 28800;
      res.setHeader("Set-Cookie", `__Host-sandhi_session=${cookie[1]}; Path=/; Max-Age=${age}; Secure; HttpOnly; SameSite=Strict`);
    }
    return res.status(result.status).json(data);
  } catch {
    return fail(503, "The casebook could not reach the laptop. Check the connection and try again.");
  }
};
