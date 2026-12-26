"""Build image sitemaps so product photos can show in Google Images.

Each page lists only its OWN photos (no duplicates across pages):
  - style pages (name contains "-cz-"): the gallery photos of that style
  - other pages: their own banner/hero photos (not other styles' thumbnails)
Writes sitemap-images-N.xml (10,000 pages each) and adds them to sitemap.xml.
Run from the repo root. Safe to run again.
"""
import glob, os, re, datetime, collections, sys
from xml.sax.saxutils import escape

BASE = "https://canzonsport.com/"
IMG = re.compile(r'https://img\.canzonsport\.com/[^"\'\s)<>]+?\.(?:webp|jpg|jpeg|png)', re.I)
GALLERY = re.compile(r'/cz-([a-z0-9]+?)-(\d{2})\.(?:webp|jpg|jpeg|png)$', re.I)
PER_FILE = 10000
today = datetime.date.today().isoformat()

def page_url(f):
    return BASE if f == "index.html" else BASE + f

def own_images(f, html):
    imgs = list(dict.fromkeys(IMG.findall(html)))  # unique, page order
    if "-cz-" in f:
        codes = collections.Counter(m.group(1).lower() for u in imgs if (m := GALLERY.search(u)))
        if not codes:
            return []
        main = codes.most_common(1)[0][0]
        return [u for u in imgs if (m := GALLERY.search(u)) and m.group(1).lower() == main][:20]
    return [u for u in imgs if not GALLERY.search(u)][:50]

entries, total = [], 0
for f in sorted(glob.glob("*.html")):
    if f == "404.html":
        continue
    with open(f, encoding="utf-8", errors="ignore") as fh:
        html = fh.read()
    if re.search(r'<meta[^>]+name="robots"[^>]+noindex', html, re.I):
        continue
    imgs = own_images(f, html)
    if imgs:
        entries.append((page_url(f), imgs))
        total += len(imgs)

chunks = [entries[i:i + PER_FILE] for i in range(0, len(entries), PER_FILE)]
for i, part in enumerate(chunks, 1):
    with open(f"sitemap-images-{i}.xml", "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        fh.write('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                 'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n')
        for url, imgs in part:
            fh.write(f"<url><loc>{escape(url)}</loc>")
            for u in imgs:
                fh.write(f"<image:image><image:loc>{escape(u)}</image:loc></image:image>")
            fh.write("</url>\n")
        fh.write("</urlset>\n")
for old in glob.glob("sitemap-images-*.xml"):
    n = re.search(r"(\d+)", old)
    if n and int(n.group(1)) > len(chunks):
        os.remove(old)

# Add image sitemaps to the index (keep the page sitemaps already listed)
idx = open("sitemap.xml", encoding="utf-8").read() if os.path.exists("sitemap.xml") else ""
pages = [l for l in re.findall(r"<sitemap>.*?</sitemap>", idx, re.S) if "sitemap-images-" not in l]
with open("sitemap.xml", "w", encoding="utf-8") as fh:
    fh.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    fh.write('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for l in pages:
        fh.write(l + "\n")
    for i in range(1, len(chunks) + 1):
        fh.write(f"<sitemap><loc>{BASE}sitemap-images-{i}.xml</loc><lastmod>{today}</lastmod></sitemap>\n")
    fh.write("</sitemapindex>\n")

print(f"pages with photos: {len(entries)}, photos: {total}, files: {len(chunks)}")
