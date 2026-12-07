# ShopFinder Pro 1.1 — Dual Edition

## Android / Pydroid 3
This mode does NOT install or import `apify`, `apify_client`, `impit`, `curl_cffi`, or Rust.

1. Extract the ZIP.
2. In Pydroid terminal, enter the extracted project folder.
3. Install:
   `pip install -r requirements-local.txt`
4. Run:
   `python local_main.py --queries "iPhone 16" "Samsung Galaxy S25" --max-results 8`
   Or use a text file:
   `python local_main.py --input queries.example.txt`

JSON and CSV files are saved in the `output` folder.

## Apify Cloud
1. Create an Actor in Apify Console.
2. Upload the complete project with `actor.json`, `Dockerfile` and `input_schema.json` at root.
3. Build it. Docker installs `requirements-apify.txt` in the Linux container.
4. Run with:
```json
{
  "searchQueries": ["iPhone 16", "Samsung Galaxy S25"],
  "maxResultsPerQuery": 10,
  "maxConcurrency": 5
}
```
5. Export JSON or CSV from the Actor's default Dataset.

## Why the previous error happened
The Android/Pydroid Python 3.13 environment attempted to build `impit` through the Apify client dependency chain. That package's Rust build reported the platform unsupported. The local runner now uses only Requests and BeautifulSoup, so it avoids that dependency chain. Apify SDK is installed only inside the Apify Linux Docker build.

## Limits
Search and page layouts can change; some sites block automated requests. Prices may be variant-, region-, tax-, shipping- or coupon-dependent. Payment detection is based on public technical signatures and does not prove a gateway is active or available at checkout. This tool does not log in, bypass CAPTCHA/access controls, submit checkout forms, or make purchases. Respect site terms, robots guidance, rate limits and applicable law.
