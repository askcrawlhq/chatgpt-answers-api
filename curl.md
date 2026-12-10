# ChatGPT answers with curl

Every step below works with the free demo key, which returns a saved sample job and charges nothing. Swap in your own key from the [console](https://www.askcrawl.com/console/keys/) for live answers.

```bash
export API_KEY=ac_DEMO-public-samples-no-charge
```

## 1. Quote (free, creates nothing)

```bash
curl -s https://api.askcrawl.com/v1/answers/quote \
  -H "Authorization: Bearer $API_KEY" -H "Content-Type: application/json" \
  -d '{"prompts":["best crm for small business"],"engines":["chatgpt.web"],"samples":3,"country":"US"}'
```

`data.item.max_charge` is the most the job can cost.

## 2. Submit

Send the quote as a ceiling and an `Idempotency-Key`, so a retry returns the same job instead of running a second one. `wait` keeps the request open up to 50 seconds; ChatGPT usually answers in about 35.

```bash
curl -s https://api.askcrawl.com/v1/answers \
  -H "Authorization: Bearer $API_KEY" -H "Content-Type: application/json" \
  -H "Idempotency-Key: my-first-chatgpt-job" -H "X-Max-Price: 0.01" \
  -d '{"prompts":["best crm for small business"],"engines":["chatgpt.web"],"samples":3,"country":"US",
       "brands":[{"brand":"HubSpot","domains":["hubspot.com"]}],"wait":50}'
```

## 3. Check the job

Repeat until `counts.pending` is 0; `retry_after_seconds` says when to look again.

```bash
curl -s https://api.askcrawl.com/v1/jobs/JOB_ID -H "Authorization: Bearer $API_KEY"
```

## 4. Read the answers

```bash
curl -s "https://api.askcrawl.com/v1/answers?job_id=JOB_ID" -H "Authorization: Bearer $API_KEY" \
  | jq '.data.items[] | select(.engine=="chatgpt.web")
        | {prompt, status, search_queries, cited: [.citations[]? | select(.cited) | .domain], products: [.products[]?.title], brands}'
```

Pages are cursor-based: pass `next_cursor` as `&cursor=` until it is `null`. The demo key's sample job covers many platforms, which is why the filter keeps `chatgpt.web` only.

Full reference: [docs](https://www.askcrawl.com/docs/) · [OpenAPI](https://www.askcrawl.com/openapi.json) · [errors](https://www.askcrawl.com/docs/errors/)
