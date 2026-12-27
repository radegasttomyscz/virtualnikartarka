#!/usr/bin/env python3
"""Publikace článků Virtuální kartářky.

Použití:
  python3 vk_publish.py ROOT_WEBU KONCEPTY_DIR [--slug SLUG] [--date YYYY-MM-DD] [--dry-run]

KONCEPTY_DIR obsahuje plan.json a soubory NN-slug.html (koncepty s {{DATUM}}).
Bez --slug vezme první článek z plánu, který na webu ještě není.
Skript: zkopíruje článek do blog/, doplní datum, přidá kartu do magazínu (3. pozice)
i do ItemList, přidá URL do sitemapy a řádek do llms.txt, vloží zpětný odkaz do 2 článků
a spustí kontroly. Při chybě skončí nenulovým kódem a nic nezapíše.
Vypíše JSON se souhrnem (slug, title, url, backlinks), ze kterého se dá napsat commit.
"""
import argparse, datetime, glob, html, json, os, re, sys

BASE = "https://virtualnikartarka.cz"


def rd(root, p):
    return open(os.path.join(root, p), encoding="utf-8").read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("drafts")
    ap.add_argument("--slug"); ap.add_argument("--date"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    root, drafts = a.root, a.drafts
    today = a.date or datetime.date.today().isoformat()
    plan = json.load(open(os.path.join(drafts, "plan.json"), encoding="utf-8"))
    items = plan["articles"]
    if a.slug:
        item = next(x for x in items if x["slug"] == a.slug)
    else:
        pending = [x for x in items if not os.path.exists(os.path.join(root, "blog", x["slug"] + ".html"))]
        if not pending:
            print(json.dumps({"status": "empty", "message": "Všechny koncepty jsou publikované."}, ensure_ascii=False)); return 3
        item = pending[0]
    slug = item["slug"]
    target = f"blog/{slug}.html"
    if os.path.exists(os.path.join(root, target)):
        print(json.dumps({"status": "exists", "slug": slug}, ensure_ascii=False)); return 4
    src = glob.glob(os.path.join(drafts, f"*-{slug}.html"))
    assert len(src) == 1, f"koncept {slug} nenalezen"
    out = {}
    page = open(src[0], encoding="utf-8").read().replace("{{DATUM}}", today)
    assert "{{" not in page
    out[target] = page

    # magazín: karta na 3. pozici + ItemList
    blog = rd(root, "blog.html")
    meta, h2, p = item["card"]
    card = f'<a class="article-card" href="/{target}"><span class="meta">{html.escape(meta)}</span><h2>{html.escape(h2)}</h2><p>{html.escape(p)}</p></a>\n'
    m = re.search(r'(<div class="blog-grid">(?:<a class="article-card".*?</a>\n?){2})', blog, re.S)
    assert m, "blog-grid nenalezen"
    blog = blog[:m.end()] + card + blog[m.end():]
    def add_item(mm):
        d = json.loads(mm.group(1))
        lst = d["itemListElement"]
        lst.insert(0, {"@type": "ListItem", "position": 1, "name": item["h1"], "url": f"{BASE}/{target}"})
        for i, x in enumerate(lst):
            x["position"] = i + 1
        return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"
    blog, n = re.subn(r'<script type="application/ld\+json">(\{[^<]*"ItemList"[^<]*\})</script>', add_item, blog, count=1)
    assert n == 1, "ItemList v blog.html nenalezen"
    out["blog.html"] = blog

    # sitemap
    sm = rd(root, "sitemap.xml")
    sm = sm.replace("</urlset>", f"  <url>\n    <loc>{BASE}/{target}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>\n</urlset>")

    # llms.txt: za poslední řádek s /blog/ odkazem na článek (ne kartu)
    ll = rd(root, "llms.txt")
    line = f"- {BASE}/{target} — {item['llms']}"
    lines = ll.split("\n")
    idx = max(i for i, l in enumerate(lines) if l.startswith(f"- {BASE}/blog/") and "karta-" not in l.split(" — ")[0])
    lines.insert(idx + 1, line)
    out["llms.txt"] = "\n".join(lines)

    # zpětné odkazy do 2 článků: nahradí poslední odkaz v Související čtení (ne hub/nástroj)
    done = []
    for b in item["backlinks"]:
        bp = f"blog/{b}.html"
        s = out.get(bp) or rd(root, bp)
        rel = re.search(r'(<div class="article-related"><h2>Související čtení</h2><p>)(.*?)(</p></div>)', s, re.S)
        assert rel, f"related blok v {bp} nenalezen"
        links = rel.group(2).split(" · ")
        if f'/{target}"' in rel.group(2):
            continue
        protected = ["/tarot-ano-ne.html", "/vyznam-tarotovych-karet.html"] + [f'/blog/{x["slug"]}.html"' for x in items]
        cand = [i for i, l in enumerate(links) if not any(pr in l for pr in protected)]
        new_link = f'<a href="/{target}">{html.escape(item["link_text"])}</a>'
        if cand and len(links) >= 4:
            links[cand[-1]] = new_link
        else:
            links.append(new_link)
        s = s[:rel.start(2)] + " · ".join(links) + s[rel.end(2):]
        s = re.sub(r'("dateModified":\s*")[^"]*(")', rf"\g<1>{today}\2", s, count=1)
        out[bp] = s
        sm = re.sub(rf"(<loc>{re.escape(BASE)}/{re.escape(bp)}</loc>\s*<lastmod>)[^<]*", rf"\g<1>{today}", sm)
        done.append(b)
    out["sitemap.xml"] = sm

    # kontroly nad výslednou podobou webu
    errors = check(root, out, target, item)
    if errors:
        print(json.dumps({"status": "error", "errors": errors}, ensure_ascii=False, indent=1)); return 2
    if not a.dry_run:
        for pth, content in out.items():
            open(os.path.join(root, pth), "w", encoding="utf-8").write(content)
    print(json.dumps({"status": "ok" if not a.dry_run else "dry-run", "slug": slug, "title": item["title"],
                      "url": f"{BASE}/{target}", "backlinks": done, "files": sorted(out)}, ensure_ascii=False))
    return 0


def check(root, out, target, item):
    from html.parser import HTMLParser
    errs = []
    files = {os.path.relpath(p, root) for p in glob.glob(os.path.join(root, "*.html")) + glob.glob(os.path.join(root, "blog/*.html"))} | set(k for k in out if k.endswith(".html"))
    get = lambda p: out.get(p) or rd(root, p)
    exists = lambda p: p in files or os.path.exists(os.path.join(root, p))
    for p in sorted(files):
        s = get(p)
        for h in re.findall(r'href="(/[^"#?]*)', s):
            f = h.lstrip("/") or "index.html"
            if f.endswith("/"):
                f += "index.html"
            if not exists(f):
                errs.append(f"{p}: rozbitý odkaz {h}")
        for j in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try:
                json.loads(j)
            except Exception as e:
                errs.append(f"{p}: neplatné JSON-LD ({e})")
    s = out[target]
    t = re.search(r"<title>(.*?)</title>", s).group(1)
    d = re.search(r'<meta name="description" content="([^"]*)"', s).group(1)
    if len(html.unescape(t)) > 60: errs.append(f"title má {len(t)} znaků")
    if not 130 <= len(html.unescape(d)) <= 160: errs.append(f"description má {len(d)} znaků")
    if s.count("<h1") != 1: errs.append("článek nemá právě jedno H1")
    if f'rel="canonical" href="{BASE}/{target}"' not in s: errs.append("chybí canonical")
    words = len(re.sub(r"<[^>]+>", " ", re.search(r'<article class="article-body">(.*?)</article>', s, re.S).group(1)).split())
    if words < 550: errs.append(f"článek má jen {words} slov")
    return errs


if __name__ == "__main__":
    sys.exit(main())
