import json, re
from urllib.parse import urlparse, urlunparse, parse_qs
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from bs4 import BeautifulSoup

SEARCH_URL = "https://html.duckduckgo.com/html/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"}
GATEWAYS = {
"Stripe":[r"js\.stripe\.com",r"stripe\.com/v3",r"stripe"],
"PayPal":[r"paypal\.com/sdk",r"paypalobjects\.com",r"paypal"],
"Square":[r"squareup\.com",r"web\.squarecdn\.com"],
"Braintree":[r"braintreegateway\.com",r"js\.braintreegateway\.com"],
"Adyen":[r"adyen\.com",r"checkoutshopper"],
"Authorize.Net":[r"authorize\.net",r"acceptjs"],
"Worldpay":[r"worldpay\.com",r"worldpay"],
"Checkout.com":[r"checkout\.com",r"cko-"],
"Klarna":[r"klarna\.com",r"klarna"],
"Razorpay":[r"razorpay\.com",r"razorpay"],
"Shopify Payments":[r"shopify_payments"],
"Amazon Pay":[r"amazonpay",r"payments\.amazon"],
"Apple Pay":[r"apple-pay",r"ApplePaySession"],
"Google Pay":[r"google-pay",r"google\.com/pay"],
"Mollie":[r"mollie\.com",r"mollie"],
"2Checkout / Verifone":[r"2checkout\.com",r"verifone"],
"PayU":[r"payu\.",r"payu"],
"Paddle":[r"paddle\.com",r"paddle\.js"],
"Coinbase Commerce":[r"commerce\.coinbase\.com"],
"Crypto.com Pay":[r"crypto\.com/pay"]
}

def norm(url):
    if not url: return None
    if "duckduckgo.com/l/?" in url:
        url = (parse_qs(urlparse(url).query).get("uddg") or [url])[0]
    p=urlparse(url)
    if p.scheme not in ("http","https") or not p.netloc: return None
    return urlunparse((p.scheme,p.netloc,p.path or "/", "", "", ""))

def search(query, limit=10):
    r = requests.get(
        SEARCH_URL,
        params={"q": query + " buy price"},
        headers=HEADERS,
        timeout=25
    )

    print("Search HTTP:", r.status_code)
    print("Search URL:", r.url)

    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")

    selectors = [
        "a.result__a",
        "a[data-testid='result-title-a']",
        ".result a[href]",
    ]

    out = []

    for selector in selectors:
        for a in soup.select(selector):
            u = norm(a.get("href"))
            if (
                u
                and "duckduckgo.com" not in urlparse(u).netloc.lower()
                and u not in out
            ):
                out.append(u)

        if len(out) >= limit:
            break

    print("Search links found:", len(out))

    if not out:
        print("Search page preview:", soup.get_text(" ", strip=True)[:700])

    return out[:limit]
def gateways(html):
    return sorted(
        n for n, pats in GATEWAYS.items()
        if any(re.search(p, html, re.I) for p in pats)
    )
def product(html,url,query):
    s=BeautifulSoup(html,"html.parser")
    title=None
    for sel in ("h1",'meta[property="og:title"]',"title"):
        n=s.select_one(sel)
        if n:
            title=n.get("content") or n.get_text(" ",strip=True)
            if title: break
    text=s.get_text(" ",strip=True)[:180000]
    price=currency=source=None
    for sel in ('meta[property="product:price:amount"]','meta[property="og:price:amount"]','[itemprop="price"]'):
        n=s.select_one(sel)
        if n:
            v=n.get("content") or n.get_text(" ",strip=True)
            m=re.search(r"\d[\d,]*(?:\.\d{1,2})?",str(v).replace(",",""))
            if m: price=m.group(0); source="metadata"; break
    if not price:
        for script in s.select('script[type="application/ld+json"]'):
            try:
                d=json.loads(script.string or script.get_text())
                stack=d if isinstance(d,list) else [d]
                while stack and not price:
                    o=stack.pop()
                    if isinstance(o,list): stack.extend(o)
                    elif isinstance(o,dict):
                        typ=o.get("@type")
                        if typ=="Product" or (isinstance(typ,list) and "Product" in typ):
                            offers=o.get("offers"); offers=offers if isinstance(offers,list) else [offers]
                            for offer in offers:
                                if isinstance(offer,dict) and offer.get("price") is not None:
                                    price=str(offer["price"]); currency=offer.get("priceCurrency"); source="json_ld"; break
                        stack.extend(v for v in o.values() if isinstance(v,(dict,list)))
            except Exception: pass
    if not price:
        for pat in (r"(?:US\$|USD|\$|€|£|₹|AED|SAR)\s?\d[\d,]*(?:\.\d{1,2})?",r"\d[\d,]*(?:\.\d{1,2})?\s?(?:USD|EUR|GBP|AED|SAR)"):
            m=re.search(pat,text,re.I)
            if m:
                n=re.search(r"\d[\d,]*(?:\.\d{1,2})?",m.group(0))
                price=n.group(0).replace(",","") if n else m.group(0); source="page_text"; break
    if not currency:
        for code in ("USD","EUR","GBP","AED","SAR","CAD","AUD","INR","JPY"):
            if re.search(rf"\b{code}\b",text,re.I): currency=code; break
        if not currency:
            currency=next((c for sym,c in (("$","USD"),("€","EUR"),("£","GBP"),("₹","INR")) if sym in text),None)
    img=s.select_one('meta[property="og:image"]')
    can=s.select_one('link[rel="canonical"]')
    final=norm(can.get("href")) if can else url
    return {"query":query,"store":urlparse(final).netloc.lower(),"product_title":title[:300] if title else None,
      "price":price,"currency":currency,"product_url":final,"image_url":img.get("content") if img else None,
      "payment_gateways_detected":gateways(html),"price_source":source}

def fetch(url,q):
    r=requests.get(url,headers=HEADERS,timeout=25,allow_redirects=True)
    if r.status_code>=400 or "html" not in r.headers.get("content-type","").lower(): return None
    return product(r.text,r.url,q)

def run_searches(queries,limit=10,workers=5,log=print):
    rows=[]; seen=set()
    for q in queries:
        log("Searching: "+q)
        try: urls=search(q,limit)
        except Exception as e: log(f"Search failed ({q}): {e}"); continue
        with ThreadPoolExecutor(max_workers=max(1,min(workers,10))) as ex:
            fs={ex.submit(fetch,u,q):u for u in urls}
            for f in as_completed(fs):
                try:
                    row=f.result()
                    if row and row["product_url"] not in seen:
                        seen.add(row["product_url"]); rows.append(row)
                except Exception as e: log(f"Page failed ({fs[f]}): {e}")
    def sortkey(x):
        try:return (x.get("currency") or "ZZZ",float(x["price"]))
        except:return (x.get("currency") or "ZZZ",float("inf"))
    rows.sort(key=sortkey)
    ranks={}
    for row in rows:
        code=row.get("currency") or "UNKNOWN"
        ranks[code]=ranks.get(code,0)+1
        row["price_rank_within_currency"]=ranks[code]
    return rows
