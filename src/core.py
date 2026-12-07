import json
import re
from urllib.parse import urlparse, urlunparse, parse_qs
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup

SEARCH_URL = "https://html.duckduckgo.com/html/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}

GATEWAYS = {
    "Stripe": [r"js\.stripe\.com", r"stripe\.com/v3", r"stripe"],
    "PayPal": [r"paypal\.com/sdk", r"paypalobjects\.com", r"paypal"],
    "Square": [r"squareup\.com", r"web\.squarecdn\.com"],
    "Braintree": [r"braintreegateway\.com", r"js\.braintreegateway\.com"],
    "Adyen": [r"adyen\.com", r"checkoutshopper"],
    "Authorize.Net": [r"authorize\.net", r"acceptjs"],
    "Worldpay": [r"worldpay\.com", r"worldpay"],
    "Checkout.com": [r"checkout\.com", r"cko-"],
    "Klarna": [r"klarna\.com", r"klarna"],
    "Razorpay": [r"razorpay\.com", r"razorpay"],
    "Shopify Payments": [r"shopify_payments"],
    "Amazon Pay": [r"amazonpay", r"payments\.amazon"],
    "Apple Pay": [r"apple-pay", r"ApplePaySession"],
    "Google Pay": [r"google-pay", r"google\.com/pay"],
    "Mollie": [r"mollie\.com", r"mollie"],
    "2Checkout / Verifone": [r"2checkout\.com", r"verifone"],
    "PayU": [r"payu\.", r"payu"],
    "Paddle": [r"paddle\.com", r"paddle\.js"],
    "Coinbase Commerce": [r"commerce\.coinbase\.com"],
    "Crypto.com Pay": [r"crypto\.com/pay"],
}


def _proxy_dict(proxy_url):
    return {"http": proxy_url, "https": proxy_url} if proxy_url else None


def norm(url):
    if not url:
        return None
    if "duckduckgo.com/l/?" in url:
        url = (parse_qs(urlparse(url).query).get("uddg") or [url])[0]
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc:
        return None
    return urlunparse((p.scheme, p.netloc, p.path or "/", "", "", ""))


def search(query, limit=10, proxy_url=None):
    r = requests.get(
        SEARCH_URL,
        params={"q": query + " buy price"},
        headers=HEADERS,
        proxies=_proxy_dict(proxy_url),
        timeout=40,
    )
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    selectors = ("a.result__a", "a[data-testid='result-title-a']", ".result a[href]")
    for selector in selectors:
        for a in soup.select(selector):
            u = norm(a.get("href"))
            if (
                u
                and not any(x in urlparse(u).netloc.lower()
                            for x in ("duckduckgo.com", "google.com", "bing.com"))
                and u not in out
            ):
                out.append(u)
            if len(out) >= limit:
                return out[:limit]
    return out[:limit]


def gateways(html):
    return sorted(
        name for name, patterns in GATEWAYS.items()
        if any(re.search(pattern, html, re.I) for pattern in patterns)
    )


def product(html, url, query):
    soup = BeautifulSoup(html, "html.parser")
    title = None
    for selector in ("h1", 'meta[property="og:title"]', "title"):
        node = soup.select_one(selector)
        if node:
            title = node.get("content") or node.get_text(" ", strip=True)
            if title:
                break

    page_text = soup.get_text(" ", strip=True)[:180000]
    price = currency = price_source = None

    for selector in (
        'meta[property="product:price:amount"]',
        'meta[property="og:price:amount"]',
        '[itemprop="price"]',
    ):
        node = soup.select_one(selector)
        if node:
            value = node.get("content") or node.get_text(" ", strip=True)
            match = re.search(r"\d[\d,]*(?:\.\d{1,2})?", str(value).replace(",", ""))
            if match:
                price = match.group(0)
                price_source = "metadata"
                break

    if not price:
        for script in soup.select('script[type="application/ld+json"]'):
            try:
                data = json.loads(script.string or script.get_text())
                stack = data if isinstance(data, list) else [data]
                while stack and not price:
                    obj = stack.pop()
                    if isinstance(obj, list):
                        stack.extend(obj)
                    elif isinstance(obj, dict):
                        typ = obj.get("@type")
                        if typ == "Product" or (
                            isinstance(typ, list) and "Product" in typ
                        ):
                            offers = obj.get("offers")
                            offers = offers if isinstance(offers, list) else [offers]
                            for offer in offers:
                                if isinstance(offer, dict) and offer.get("price") is not None:
                                    price = str(offer["price"])
                                    currency = offer.get("priceCurrency")
                                    price_source = "json_ld"
                                    break
                        stack.extend(v for v in obj.values() if isinstance(v, (dict, list)))
            except Exception:
                pass

    if not price:
        patterns = (
            r"(?:US\$|USD|\$|€|£|₹|AED|SAR)\s?\d[\d,]*(?:\.\d{1,2})?",
            r"\d[\d,]*(?:\.\d{1,2})?\s?(?:USD|EUR|GBP|AED|SAR)",
        )
        for pattern in patterns:
            match = re.search(pattern, page_text, re.I)
            if match:
                number = re.search(r"\d[\d,]*(?:\.\d{1,2})?", match.group(0))
                price = number.group(0).replace(",", "") if number else match.group(0)
                price_source = "page_text"
                break

    if not currency:
        for code in ("USD", "EUR", "GBP", "AED", "SAR", "CAD", "AUD", "INR", "JPY"):
            if re.search(rf"\b{code}\b", page_text, re.I):
                currency = code
                break
        if not currency:
            currency = next(
                (code for symbol, code in (("$", "USD"), ("€", "EUR"), ("£", "GBP"), ("₹", "INR"))
                 if symbol in page_text),
                None,
            )

    image_node = soup.select_one('meta[property="og:image"]')
    canonical = soup.select_one('link[rel="canonical"]')
    final_url = norm(canonical.get("href")) if canonical else url

    return {
        "query": query,
        "store": urlparse(final_url).netloc.lower(),
        "product_title": title[:300] if title else None,
        "price": price,
        "currency": currency,
        "product_url": final_url,
        "image_url": image_node.get("content") if image_node else None,
        "payment_gateways_detected": gateways(html),
        "price_source": price_source,
    }


def fetch(url, query, proxy_url=None):
    response = requests.get(
        url,
        headers=HEADERS,
        proxies=_proxy_dict(proxy_url),
        timeout=40,
        allow_redirects=True,
    )
    if response.status_code >= 400 or "html" not in response.headers.get("content-type", "").lower():
        return None
    return product(response.text, response.url, query)


def run_searches(queries, limit=10, workers=5, log=print, proxy_url=None):
    rows = []
    seen = set()
    for query in queries:
        log("Searching: " + query)
        try:
            urls = search(query, limit, proxy_url)
            log(f"Search links found: {len(urls)}")
        except Exception as exc:
            log(f"Search failed ({query}): {exc}")
            continue

        with ThreadPoolExecutor(max_workers=max(1, min(workers, 10))) as executor:
            futures = {
                executor.submit(fetch, url, query, proxy_url): url
                for url in urls
            }
            for future in as_completed(futures):
                try:
                    row = future.result()
                    if row and row["product_url"] not in seen:
                        seen.add(row["product_url"])
                        rows.append(row)
                except Exception as exc:
                    log(f"Page failed ({futures[future]}): {exc}")

    def sort_key(item):
        try:
            return (item.get("currency") or "ZZZ", float(item["price"]))
        except (TypeError, ValueError, KeyError):
            return (item.get("currency") or "ZZZ", float("inf"))

    rows.sort(key=sort_key)
    ranks = {}
    for row in rows:
        code = row.get("currency") or "UNKNOWN"
        ranks[code] = ranks.get(code, 0) + 1
        row["price_rank_within_currency"] = ranks[code]
    return rows
