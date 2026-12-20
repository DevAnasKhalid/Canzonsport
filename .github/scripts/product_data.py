"""Complete Google product data on style pages.

For every style page (file name contains -cz-<code>-):
  * Product JSON-LD with no "offers" gets the category's AggregateOffer
    (price range copied from the category page the breadcrumb points to).
  * Product JSON-LD with no "image" gets the page's own gallery photos (max 3).
  * og:image / twitter:image that still show the generic og-image.png get
    the first product photo.
Only these fields change. Run from the repo root:  python3 product_data.py [glob]
Writes the list of changed files to /tmp/changed.txt.
"""
import glob, json, re, sys

SITE = "https://canzonsport.com/"
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
STYLE = re.compile(r"-cz-[a-z]+\d+-")


def num(x):
    return int(x) if float(x).is_integer() else x


def ld_blocks(s):
    for m in LD.finditer(s):
        try:
            yield m, json.loads(m.group(2))
        except Exception:
            continue


def category_prices():
    prices = {}
    for f in glob.glob("*.html"):
        if STYLE.search(f):
            continue
        s = open(f, encoding="utf-8", errors="ignore").read()
        if "AggregateOffer" not in s:
            continue
        for _, d in ld_blocks(s):
            for it in (d.get("@graph", [d]) if isinstance(d, dict) else d):
                off = isinstance(it, dict) and it.get("offers")
                if isinstance(off, dict) and off.get("@type") == "AggregateOffer":
                    prices[SITE + f] = off
    # Hub page with no price of its own: use the range of its jacket categories.
    jackets = [prices.get(SITE + p) for p in ("custom-bomber-jackets.html", "custom-puffer-jackets.html",
               "custom-track-jackets.html", "custom-windbreakers.html", "custom-varsity-jackets.html")]
    jackets = [j for j in jackets if j]
    if jackets and SITE + "jacket-manufacturer.html" not in prices:
        prices[SITE + "jacket-manufacturer.html"] = {
            "priceCurrency": "USD",
            "lowPrice": num(min(float(j["lowPrice"]) for j in jackets)),
            "highPrice": num(max(float(j["highPrice"]) for j in jackets)),
            "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 25, "unitText": "piece"},
        }
    return prices


def main():
    pattern = sys.argv[1] if len(sys.argv) > 1 else "*.html"
    if pattern.startswith("@"):  # @/path/list.txt = one file name per line
        names = [l.strip() for l in open(pattern[1:]) if l.strip()]
    else:
        names = glob.glob(pattern)
    files = sorted(f for f in names if STYLE.search(f) and f.endswith(".html"))
    prices = category_prices()
    print(f"category prices found: {len(prices)}")
    changed, stats = [], {"offers": 0, "image": 0, "og": 0, "no_cat_price": 0}
    for f in files:
        s = open(f, encoding="utf-8", errors="ignore").read()
        orig = s
        code = re.search(r"-(cz-[a-z]+\d+)-", f).group(1)
        photos = []
        for u in re.findall(r'https://img\.canzonsport\.com/images/[A-Za-z0-9._-]+\.webp', s):
            if u not in photos and re.search(r"/cz-[a-z]+\d+-0\d\.webp$", u):
                photos.append(u)
        # gallery photos belong to this product: same code as the first one
        if photos:
            stem = re.search(r"/(cz-[a-z]+\d+)-0\d\.webp$", photos[0]).group(1)
            photos = [u for u in photos if f"/{stem}-0" in u][:3]
        cat_url = None
        prod = None
        for m, d in ld_blocks(s):
            if isinstance(d, dict) and d.get("@type") == "BreadcrumbList":
                items = d.get("itemListElement", [])
                if items:
                    cat_url = items[-1].get("item")
            if isinstance(d, dict) and d.get("@type") == "Product":
                prod = (m, d)
        if prod:
            m, d = prod
            dirty = False
            if "offers" not in d:
                cat = prices.get(cat_url or "")
                if cat:
                    d["offers"] = {
                        "@type": "AggregateOffer",
                        "priceCurrency": cat.get("priceCurrency", "USD"),
                        "lowPrice": cat["lowPrice"],
                        "highPrice": cat["highPrice"],
                        "offerCount": 1,
                        "url": SITE + f,
                        "eligibleQuantity": cat.get("eligibleQuantity",
                            {"@type": "QuantitativeValue", "minValue": 25, "unitText": "piece"}),
                        "seller": {"@type": "Organization", "name": "Canzon Sport"},
                    }
                    stats["offers"] += 1
                    dirty = True
                else:
                    stats["no_cat_price"] += 1
            if not d.get("image") and photos:
                d["image"] = photos
                stats["image"] += 1
                dirty = True
            if dirty:
                new = m.group(1) + json.dumps(d, ensure_ascii=False) + m.group(3)
                s = s[:m.start()] + new + s[m.end():]
        if photos:
            s2, n = re.subn(r'((?:property="og:image"|name="twitter:image") content=")https://canzonsport\.com/og-image\.png"',
                            lambda mm: mm.group(1) + photos[0] + '"', s)
            if n:
                stats["og"] += 1
                s = s2
        if s != orig:
            open(f, "w", encoding="utf-8").write(s)
            changed.append(f)
    print(f"style pages scanned={len(files)} changed={len(changed)} {stats}")
    open("/tmp/changed.txt", "w").write("\n".join(changed))


if __name__ == "__main__":
    main()
