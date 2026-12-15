const assert = require("node:assert/strict");
const bridge = require("../SandhiTrack-Vercel/api/bridge.js");
const originalFetch = global.fetch;
// The test server uses loopback HTTP in place of the tunnel's TLS endpoint.
global.fetch = (url, init) => {
  assert.equal(new URL(url).origin, "https://demo.test");
  return originalFetch("http://127.0.0.1:" + process.env.TEST_PORT + new URL(url).pathname, init);
};

let cookie = "";
async function request(url, body, expected, origin = "https://site.test") {
  const headers = { host: "site.test", origin, "content-type": "application/json", cookie };
  const res = {
    status(code) { this.code = code; return this; },
    json(data) { this.data = data; },
    setHeader(name, value) {
      if (name === "Set-Cookie") {
        assert.match(value, /^__Host-sandhi_session=.*; Path=\/; Max-Age=\d+; Secure; HttpOnly; SameSite=Strict$/);
        cookie = value.split(";")[0];
      }
    }
  };
  await bridge({ method: body ? "POST" : "GET", headers, url, body }, res);
  assert.equal(res.code, expected, url + " " + (res.data?.error || ""));
  return res.data;
}

(async () => {
  const account = { name: "Demo Reviewer", username: "test.reviewer", password: "fixture-only-password" };
  await request("/api/register", account, 403, "https://other.test");
  await request("/api/register", { ...account, password: "short" }, 400);
  await request("/api/bridge?route=register", account, 200);
  assert.match(cookie, /^__Host-sandhi_session=[\w-]{43}$/);
  assert.equal((await request("/api/session", null, 200)).username, account.username);
  await request("/api/cases/ST-001/timeline", null, 200);
  const path="/api/cases/ST-001/";
  const {token}=await request(path+"invite",{},201);
  const checkin={token,adherence:"Full",pain:4};
  await request(path+"safety",{plan:"Review diary."},201);
  await request(path+"export",{},400);
  await request("/api/signout", {}, 200);
  await request("/api/patient-checkin",checkin,201);
  await request("/api/patient-checkin",checkin,400);
  await request("/api/session", null, 401);
  await request("/api/register", account, 400);
  await request("/api/signin", account, 200);
  assert.equal((await request("/api/session", null, 200)).name, account.name);
})();
