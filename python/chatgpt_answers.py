"""Ask ChatGPT (chatgpt.com, signed out) a question and read back the answers as JSON.

Standard library only (Python 3.9+). The script calls the hosted AskCrawl API; it does not scrape anything itself.

    export ASKCRAWL_API_KEY=ac_DEMO-public-samples-no-charge    # free demo key: returns a saved sample job
    python3 chatgpt_answers.py "best crm for small business"               # quote only: free, creates nothing
    python3 chatgpt_answers.py "best crm for small business" --submit      # run it, wait, print the answers
    python3 chatgpt_answers.py "best crm for small business" --samples 3 --country GB \\
        --brand HubSpot --brand-domain hubspot.com --submit
    python3 chatgpt_answers.py "..." --submit --json > answers.json         # raw JSON, one answer per line

Prices and countries: https://api.askcrawl.com/v1/catalog
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import hashlib

API = "https://api.askcrawl.com"
ENGINE = "chatgpt.web"


def call(method, path, body=None, headers=None):
    request = urllib.request.Request(
        API + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["ASKCRAWL_API_KEY"],
            "Content-Type": "application/json",
            **(headers or {}),
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.load(response)["data"]
    except urllib.error.HTTPError as error:
        problem = json.load(error)
        # Errors are never charged, except settlement_unknown: retry with the same Idempotency-Key.
        sys.exit(f"{problem['code']}: {problem['message']} (charged: {problem.get('charged')}) {problem.get('docs_url', '')}")


def answers_of(job_id):
    cursor = None
    while True:
        query = urllib.parse.urlencode({"job_id": job_id, **({"cursor": cursor} if cursor else {})})
        page = call("GET", f"/v1/answers?{query}")
        yield from page["items"]
        cursor = page.get("next_cursor")
        if not cursor:
            return


def show(answer):
    print(f"\n=== {answer['prompt']}  (run {answer['sample']['index']}/{answer['sample']['of']}) {answer['status']}")
    if answer["status"] != "answered":
        print("   ", answer.get("failure_reason"))
        return
    conditions = answer["conditions"]
    print(f"model {answer.get('model')} · {conditions['surface']}, {conditions['login']} · captured {answer['evidence']['captured_at']}")
    text = " ".join((answer.get("text") or "").split())
    print(text[:400] + ("…" if len(text) > 400 else ""))
    if answer.get("search_queries"):
        print("searched for:", "; ".join(answer["search_queries"]))
    for c in answer.get("citations") or []:
        print(f"  [{c['position']}] {'cited' if c.get('cited') else 'found'}  {c['domain']}  {c['url']}")
    for p in answer.get("products") or []:
        print(f"  product {p['position']}: {p['title']}" + (f"  ({p['label']})" if p.get("label") else ""))
    for b in answer.get("brands") or []:
        print("  brand", json.dumps(b, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="Get ChatGPT web answers with citations as JSON via the AskCrawl API.")
    parser.add_argument("prompts", nargs="+", help="one or more questions")
    parser.add_argument("--samples", type=int, default=1, help="ask each prompt this many times (answers vary between runs)")
    parser.add_argument("--country", help="two-letter country code; see region in /v1/catalog")
    parser.add_argument("--brand", action="append", default=[], help="a brand to track (repeatable)")
    parser.add_argument("--brand-domain", action="append", default=[], help="a domain for the brand given just before it")
    parser.add_argument("--submit", action="store_true", help="run a real job (charged, except with the demo key)")
    parser.add_argument("--json", action="store_true", help="print raw answers as JSON lines")
    args = parser.parse_args()
    if "ASKCRAWL_API_KEY" not in os.environ:
        sys.exit("Set ASKCRAWL_API_KEY first: a key from https://www.askcrawl.com/console/keys/?utm_source=chatgpt-answers-api or ac_DEMO-public-samples-no-charge")

    body = {"prompts": args.prompts, "engines": [ENGINE], "samples": args.samples}
    if args.country:
        body["country"] = args.country
    if args.brand:
        body["brands"] = [{"brand": name} for name in args.brand]
        if args.brand_domain:
            body["brands"][-1]["domains"] = args.brand_domain

    quote = call("POST", "/v1/answers/quote", body)["item"]
    print(f"{quote['answers']} answers, at most ${quote['max_charge']}", file=sys.stderr)
    if not args.submit:
        print("Quote only. Add --submit to collect.", file=sys.stderr)
        return

    # Same inputs reuse the same job. Change run-1 to run-2 for another collection.
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]
    key = os.getenv("IDEMPOTENCY_KEY") or f"chatgpt-answers-api-python-{digest}-run-1"
    job = call("POST", "/v1/answers", {**body, "wait": 50},
               {"Idempotency-Key": key, "X-Max-Price": quote["max_charge"]})["item"]
    print(f"job {job['id']} (Idempotency-Key {key})", file=sys.stderr)
    while job["counts"]["pending"]:
        time.sleep(job.get("retry_after_seconds") or 15)
        job = call("GET", f"/v1/jobs/{job['id']}")["item"]
        print(f"  {job['status']}: {job['counts']}  charged ${job['charged']}", file=sys.stderr)

    for answer in answers_of(job["id"]):
        if answer["engine"] != ENGINE:  # the demo key's sample job covers many platforms
            continue
        print(json.dumps(answer, ensure_ascii=False)) if args.json else show(answer)


if __name__ == "__main__":
    main()
