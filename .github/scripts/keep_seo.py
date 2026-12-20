"""Keep SEO titles/descriptions when an upload pack overwrites existing pages.

  python3 keep_seo.py save    <list-of-files>   # before unzip: remember current tags
  python3 keep_seo.py restore <list-of-files>   # after unzip: put the remembered tags back

Only <title>, meta description, og:title and og:description are kept. Pages that
did not exist before the pack are left as the pack made them.
"""
import json, os, re, sys

STORE = "/tmp/keep_seo.json"
TAGS = [
    (r"<title>[^<]*</title>", None),
    (r'<meta name="description" content="[^"]*"', None),
    (r'<meta property="og:title" content="[^"]*"', None),
    (r'<meta property="og:description" content="[^"]*"', None),
]


def files(listfile):
    return [l.strip() for l in open(listfile) if l.strip().endswith(".html")]


def save(listfile):
    kept = {}
    for f in files(listfile):
        if os.path.exists(f):
            s = open(f, encoding="utf-8", errors="ignore").read()
            kept[f] = [(m.group(0) if (m := re.search(p, s)) else None) for p, _ in TAGS]
    json.dump(kept, open(STORE, "w"))
    print(f"kept SEO tags of {len(kept)} existing pages")


def restore(listfile):
    if not os.path.exists(STORE):
        return
    kept = json.load(open(STORE))
    n = 0
    for f, vals in kept.items():
        if not os.path.exists(f):
            continue
        s = open(f, encoding="utf-8", errors="ignore").read()
        new = s
        for (p, _), v in zip(TAGS, vals):
            if v:
                new = re.sub(p, lambda m: v, new, count=1)
        if new != s:
            open(f, "w", encoding="utf-8").write(new)
            n += 1
    print(f"restored SEO tags on {n} pages")


if __name__ == "__main__":
    {"save": save, "restore": restore}[sys.argv[1]](sys.argv[2])
