// Ask ChatGPT (chatgpt.com, signed out) a question and read back the answers as JSON.
// Node.js 18+, no packages. The script calls the hosted AskCrawl API; it does not scrape anything itself.
//
//   export ASKCRAWL_API_KEY=ac_DEMO-public-samples-no-charge   # free demo key: returns a saved sample job
//   node chatgpt_answers.mjs "best crm for small business"            # quote only: free, creates nothing
//   node chatgpt_answers.mjs "best crm for small business" --submit   # run it, wait, print the answers
//   node chatgpt_answers.mjs "best crm for small business" --samples 3 --country GB \
//     --brand HubSpot --brand-domain hubspot.com --submit
//   node chatgpt_answers.mjs "..." --submit --json > answers.jsonl     # raw JSON, one answer per line
//
// Prices and countries: https://api.askcrawl.com/v1/catalog
import { createHash } from "node:crypto";
import { parseArgs } from "node:util";

const API = "https://api.askcrawl.com";
const ENGINE = "chatgpt.web";

const { values: opts, positionals: prompts } = parseArgs({
  allowPositionals: true,
  options: {
    samples: { type: "string", default: "1" },
    country: { type: "string" },
    brand: { type: "string", multiple: true, default: [] },
    "brand-domain": { type: "string", multiple: true, default: [] },
    submit: { type: "boolean", default: false },
    json: { type: "boolean", default: false },
  },
});
if (!process.env.ASKCRAWL_API_KEY) {
  console.error("Set ASKCRAWL_API_KEY first: a key from https://www.askcrawl.com/console/keys/?utm_source=chatgpt-answers-api or ac_DEMO-public-samples-no-charge");
  process.exit(1);
}
if (prompts.length === 0) {
  console.error('Usage: node chatgpt_answers.mjs "your question" [--samples 3] [--country US] [--brand Name --brand-domain name.com] [--submit] [--json]');
  process.exit(1);
}

async function call(method, path, body, headers = {}) {
  const response = await fetch(API + path, {
    method,
    headers: { Authorization: `Bearer ${process.env.ASKCRAWL_API_KEY}`, "Content-Type": "application/json", ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const payload = await response.json();
  if (!response.ok) {
    // Errors are never charged, except settlement_unknown: retry with the same Idempotency-Key.
    throw new Error(`${payload.code}: ${payload.message} (charged: ${payload.charged}) ${payload.docs_url ?? ""}`);
  }
  return payload.data;
}

function show(answer) {
  console.log(`\n=== ${answer.prompt}  (run ${answer.sample.index}/${answer.sample.of}) ${answer.status}`);
  if (answer.status !== "answered") return console.log("   ", answer.failure_reason);
  const { surface, login } = answer.conditions;
  console.log(`model ${answer.model} · ${surface}, ${login} · captured ${answer.evidence.captured_at}`);
  const text = (answer.text ?? "").split(/\s+/).join(" ");
  console.log(text.length > 400 ? `${text.slice(0, 400)}…` : text);
  if (answer.search_queries?.length) console.log("searched for:", answer.search_queries.join("; "));
  for (const c of answer.citations ?? []) console.log(`  [${c.position}] ${c.cited ? "cited" : "found"}  ${c.domain}  ${c.url}`);
  for (const p of answer.products ?? []) console.log(`  product ${p.position}: ${p.title}${p.label ? `  (${p.label})` : ""}`);
  for (const b of answer.brands ?? []) console.log("  brand", JSON.stringify(b));
}

const body = { prompts, engines: [ENGINE], samples: Number(opts.samples) };
if (opts.country) body.country = opts.country;
if (opts.brand.length) {
  body.brands = opts.brand.map((brand) => ({ brand }));
  if (opts["brand-domain"].length) body.brands.at(-1).domains = opts["brand-domain"];
}

const quote = (await call("POST", "/v1/answers/quote", body)).item;
console.error(`${quote.answers} answers, at most $${quote.max_charge}`);
if (!opts.submit) {
  console.error("Quote only. Add --submit to collect.");
  process.exit(0);
}

// Same inputs reuse the same job. Change run-1 to run-2 for another collection.
const digest = createHash("sha256").update(JSON.stringify(body)).digest("hex").slice(0, 12);
const key = process.env.IDEMPOTENCY_KEY || `chatgpt-answers-api-node-${digest}-run-1`;
let job = (await call("POST", "/v1/answers", { ...body, wait: 50 }, { "Idempotency-Key": key, "X-Max-Price": quote.max_charge })).item;
console.error(`job ${job.id} (Idempotency-Key ${key})`);
while (job.counts.pending) {
  await new Promise((resolve) => setTimeout(resolve, (job.retry_after_seconds ?? 15) * 1000));
  job = (await call("GET", `/v1/jobs/${job.id}`)).item;
  console.error(`  ${job.status}: ${JSON.stringify(job.counts)}  charged $${job.charged}`);
}

let cursor;
do {
  const page = await call("GET", `/v1/answers?${new URLSearchParams({ job_id: job.id, ...(cursor ? { cursor } : {}) })}`);
  for (const answer of page.items) {
    if (answer.engine !== ENGINE) continue; // the demo key's sample job covers many platforms
    opts.json ? console.log(JSON.stringify(answer)) : show(answer);
  }
  cursor = page.next_cursor;
} while (cursor);
