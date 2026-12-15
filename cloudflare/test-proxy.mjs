import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const template = await readFile(new URL("./dashboard-demo.template.js", import.meta.url), "utf8");
const { default: worker } = await import(
  "data:text/javascript;base64," + Buffer.from(template.replace("__ASSETS__", "{}").replace("__SUPABASE_BACKEND__", await readFile(new URL("./supabase-backend.js", import.meta.url), "utf8")).replace("__WORKSPACE_API__", await readFile(new URL("./workspace-api.js", import.meta.url), "utf8"))).toString("base64")
);

test("unconfigured worker retains synthetic health", async () => {
  const response = await worker.fetch(new Request("https://demo.example/api/v1/health"), {});
  assert.equal((await response.json()).mode, "demo");
});

test("rejects unsafe backend origins", async () => {
  for (const origin of ["http://x.onrender.com", "https://evil.example", "https://x.onrender.com/path"]) {
    const response = await worker.fetch(new Request("https://demo.example/api/v1/health"),
      { MYGEN_API_ORIGIN: origin });
    assert.equal(response.status, 503);
  }
});

test("forwards only required headers to the configured backend", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async (url, options) => {
    assert.equal(String(url), "https://example.onrender.com/api/v1/patients/?limit=2");
    assert.equal(options.headers.get("authorization"), "Bearer example");
    assert.equal(options.headers.get("cookie"), null);
    assert.equal(options.redirect, "manual");
    return new Response('[]', {headers: {"content-type": "application/json", "set-cookie": "x=y"}});
  };
  try {
    const response = await worker.fetch(new Request("https://demo.example/api/v1/patients/?limit=2",
      {headers: {authorization: "Bearer example", cookie: "private=1"}}),
      {MYGEN_API_ORIGIN: "https://example.onrender.com"});
    assert.equal(response.status, 200);
    assert.equal(response.headers.get("set-cookie"), null);
    assert.equal(response.headers.get("cache-control"), "no-store");
  } finally { globalThis.fetch = original; }
});
