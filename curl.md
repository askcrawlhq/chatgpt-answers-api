# ChatGPT answers with curl

Every step below works with the free demo key, which returns a saved sample job and charges nothing. Swap in your own key from the [console](https://www.askcrawl.com/console/keys/?utm_source=chatgpt-answers-api) for live answers.

```bash
export ASKCRAWL_API_KEY=ac_DEMO-public-samples-no-charge
```

## 1. Quote (free, creates nothing)

```bash
curl -s https://api.askcrawl.com/v1/answers/quote \
  -H "Authorization: Bearer $ASKCRAWL_API_KEY" -H "Content-Type: application/json" \
  -d '{"prompts":["best crm for small business"],"engines":["chatgpt.web"],"samples":3,"country":"US"}'
```

`data.item.max_charge` is the most the job can cost.

## 2. Submit

Use the quote as a ceiling. The example uses `jq` and a fixed request ID. Rerunning it retrieves the same job. `wait` keeps the request open up to 50 seconds; ChatGPT usually answers in about 35.

```bash
# Rerun to get the same job at no extra charge. For a new run, change run-1 to run-2.
JOB_ID=$(jq -n empty && curl -sS https://api.askcrawl.com/v1/answers \
  -H "Authorization: Bearer $ASKCRAWL_API_KEY" -H "Content-Type: application/json" \
  -H "Idempotency-Key: chatgpt-answers-api-crm-curl-11efe027-run-1" -H "X-Max-Price: 0.01" \
  -d '{"prompts":["best crm for small business"],"engines":["chatgpt.web"],"samples":3,"country":"US",
       "brands":[{"brand":"HubSpot","domains":["hubspot.com"]}],"wait":50}' | jq -ser '.[0].data.item.id // error(.[0].message // "Missing job ID")') &&
printf '%s\n' "$JOB_ID"
```

## 3. Check the job

Repeat until `counts.pending` is 0; `retry_after_seconds` says when to look again.

```bash
test -n "$JOB_ID" && curl -s https://api.askcrawl.com/v1/jobs/$JOB_ID -H "Authorization: Bearer $ASKCRAWL_API_KEY"
```

## 4. Read the answers

```bash
test -n "$JOB_ID" && curl -s "https://api.askcrawl.com/v1/answers?job_id=$JOB_ID" -H "Authorization: Bearer $ASKCRAWL_API_KEY" \
  | jq '.data.items[] | select(.engine=="chatgpt.web")
        | {prompt, status, search_queries, cited: [.citations[]? | select(.cited) | .domain], products: [.products[]?.title], brands}'
```

Pages are cursor-based: pass `next_cursor` as `&cursor=` until it is `null`. The demo key's sample job covers many platforms, which is why the filter keeps `chatgpt.web` only.

Full reference: [docs](https://www.askcrawl.com/docs/) · [OpenAPI](https://www.askcrawl.com/openapi.json) · [errors](https://www.askcrawl.com/docs/errors/)
