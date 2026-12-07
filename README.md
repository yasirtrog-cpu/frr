# ShopFinder Pro — Automatic Apify Proxy

## Apify Cloud
This Actor automatically creates an Apify Proxy configuration at runtime. Customers do not need to provide proxy settings in the Actor input.

The run uses the Apify account/token context of the account that starts the run. That account must have access to Apify Proxy and any applicable proxy usage may be billed to it.

Input example:
```json
{
  "searchQueries": ["iPhone 16", "Samsung Galaxy S25"],
  "maxResultsPerQuery": 10,
  "maxConcurrency": 5
}
```

## Local Android / Pydroid
The local runner intentionally does not use Apify Proxy. Install:
```bash
pip install -r requirements-local.txt
```
Run:
```bash
python local_main.py --queries "iPhone 16" "Samsung Galaxy S25" --max-results 8
```

## Important limitations
- Search and extraction are best-effort; websites may block, time out, or render product data using JavaScript.
- Payment gateway detection reports page-source technology signals, not proof that a gateway is enabled for checkout.
- No login, CAPTCHA bypass, access-control evasion, or checkout submission is performed.
