#!/usr/bin/env python3
"""Build the static pages of the Arabic AI Glossary site from data/glossary.json.

Creates:
  terms/<slug>/index.html   one page per term
  letters/<x>/index.html    one index page per first letter
  sitemap.xml, robots.txt, llms.txt

Run from the repo root:  python3 scripts/build_pages.py
"""
import json, re, os, shutil, html, datetime
from collections import defaultdict

BASE = "https://reemalyami.github.io/arabic-ai-glossary/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SDAIA_PDF = "https://sdaia.gov.sa/ar/MediaCenter/KnowledgeCenter/ResearchLibrary/SDAIAPublications15.pdf"
TODAY = datetime.date.today().isoformat()
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
STOP = {"a", "an", "the", "of", "and", "or", "for", "to", "in", "on", "by", "with", "as", "at", "from"}

e = lambda s: html.escape(str(s), quote=True)
ar = lambda n: str(n).translate(AR_DIGITS)


def base(r):
    return re.sub(r"\s*\(" + re.escape(r["abbr"]) + r"\)\s*$", "", r["en"]) if r["abbr"] else r["en"]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def letter_of(r):
    c = r["en"][0].upper()
    return c if c.isalpha() else "0-9"


def letter_slug(c):
    return c.lower()


def words(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 2}


def short(s, n=155):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


def load():
    d = json.load(open(os.path.join(ROOT, "data", "glossary.json"), encoding="utf-8"))
    rows = [dict(zip(d["fields"], r)) for r in d["rows"]]
    for r in rows:
        r["base"] = base(r)
        r["slug"] = slug(r["base"])
        r["letter"] = letter_of(r)
        r["w"] = words(r["base"])
    assert len({r["slug"] for r in rows}) == len(rows), "duplicate slugs"
    return rows


def related(r, rows, by_en, by_word, n=6):
    """Pick related terms: glossary cross-references first, then terms sharing words."""
    out, seen = [], {r["slug"]}

    def add(x):
        if x and x["slug"] not in seen:
            seen.add(x["slug"]); out.append(x)

    for t in (r["see_en"] or "").split("; ") + (r["also_en"] or "").split("; "):
        add(by_en.get(t.strip()))
    scores = defaultdict(float)
    for w in r["w"]:
        pool = by_word[w]
        if len(pool) > 80:  # too common to mean much
            continue
        for x in pool:
            if x["slug"] in seen:
                continue
            shared = len(r["w"] & x["w"])
            scores[x["slug"]] = max(scores[x["slug"]], shared / (len(x["w"]) + 1) + shared)
    bys = {x["slug"]: x for x in rows}
    for s_, _ in sorted(scores.items(), key=lambda kv: (-kv[1], len(bys[kv[0]]["base"]))):
        if len(out) >= n:
            break
        add(bys[s_])
    if len(out) < 4:  # fall back to alphabetical neighbours
        i = rows.index(r)
        for x in rows[max(0, i - 3): i] + rows[i + 1: i + 4]:
            if len(out) >= n:
                break
            add(x)
    return out[:n]


HEAD = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="المعجم العربي للذكاء الاصطناعي">
<meta property="og:locale" content="ar_SA">
<meta property="og:title" content="{ogtitle}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{base}assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{ogtitle}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{base}assets/og.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@700;800;900&family=Tajawal:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel}assets/term.css">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<div class="wrap">
<header class="top">
  <span class="who"><span>إعداد: <b>ريم اليامي</b></span><span class="h">@curiousreem</span></span>
  <a class="u" href="https://linktr.ee/curiousReem" target="_blank" rel="noopener" aria-label="حسابات ريم اليامي"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 0 0-5.66-5.66l-1 1"/><path d="M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 0 0 5.66 5.66l1-1"/></svg>حساباتي</a>
</header>
"""

FOOT = """
<form class="search" action="{rel}" method="get" role="search">
  <input name="q" type="search" placeholder="ابحثوا عن مصطلح آخر…" aria-label="ابحث عن مصطلح">
  <button type="submit">بحث</button>
</form>
<footer>
  <p>مبني على «<a href="{pdf}" target="_blank" rel="noopener">معجم البيانات والذكاء الاصطناعي</a>» (الطبعة الثالثة، ٢٠٢٦) الصادر عن الهيئة السعودية للبيانات والذكاء الاصطناعي (سدايا) بالتعاون مع مجمع الملك سلمان العالمي للغة العربية وشركاء آخرين، والحقوق محفوظة لأصحابها.</p>
  <p><a href="{rel}">المعجم العربي للذكاء الاصطناعي</a> · إعداد: ريم اليامي</p>
</footer>
</div>
<div class="toast" id="toast"></div>
<script>
(function(){{
  const gc = (p, t) => {{ try {{ if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({{path: p, title: t || p, event: true}}); }} catch(e){{}} }};
  const toast = m => {{ const t = document.getElementById('toast'); t.textContent = m; t.classList.add('on'); setTimeout(() => t.classList.remove('on'), 1300); }};
  const copy = (txt, ok) => {{ if (navigator.clipboard) navigator.clipboard.writeText(txt).then(ok, ok); else ok(); }};
  document.querySelectorAll('[data-copy]').forEach(b => b.addEventListener('click', () => {{
    const t = b.getAttribute('data-copy'); gc('term-copy/' + t, t); copy(t, () => toast('انتسخ المسمّى'));
  }}));
  document.querySelectorAll('[data-share]').forEach(b => b.addEventListener('click', () => {{
    const u = location.href.split('?')[0]; gc('term-share/' + b.getAttribute('data-share'));
    if (navigator.share) navigator.share({{title: document.title, url: u}}).catch(() => {{}});
    else copy(u, () => toast('انتسخ الرابط'));
  }}));
}})();
</script>
<script data-goatcounter="https://curiousreem.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</body>
</html>
"""


def term_page(r, rel_terms, by_en):
    url = BASE + "terms/" + r["slug"] + "/"
    rel = "../../"
    is_ref = bool(r["see_en"])
    name_en = r["base"] + (f" ({r['abbr']})" if r["abbr"] else "")
    title = f"{r['base']} بالعربي: {r['ar']} · المعجم العربي للذكاء الاصطناعي"
    if is_ref:
        desc = f"المسمّى العربي لـ {name_en} في معجم سدايا: «{r['ar']}». يُعرَّف في المعجم تحت: {r['see_ar'] or r['see_en']}."
    else:
        desc = f"المسمّى العربي لـ {name_en} في معجم سدايا: «{r['ar']}»، وهو {r['ar_def'].rstrip('.')}."
    desc = short(desc)
    ld = {
        "@context": "https://schema.org",
        "@type": "DefinedTerm",
        "name": r["ar"],
        "alternateName": [x for x in [r["base"], r["abbr"]] if x],
        "inLanguage": "ar",
        "url": url,
        "inDefinedTermSet": {"@type": "DefinedTermSet", "name": "المعجم العربي للذكاء الاصطناعي", "url": BASE},
    }
    if not is_ref:
        ld["description"] = r["ar_def"]
    ld_bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "المعجم العربي للذكاء الاصطناعي", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": r["letter"], "item": BASE + "letters/" + letter_slug(r["letter"]) + "/"},
            {"@type": "ListItem", "position": 3, "name": r["base"], "item": url},
        ],
    }
    h = HEAD.format(title=e(title), desc=e(desc), url=url, ogtitle=e(f"{r['base']} بالعربي: {r['ar']}"),
                    base=BASE, rel=rel, ld=json.dumps([ld, ld_bc], ensure_ascii=False).replace("</", "<\\/"))
    h += f'<nav class="crumb"><a href="{rel}">المعجم العربي للذكاء الاصطناعي</a> ‹ <a href="{rel}letters/{letter_slug(r["letter"])}/">{e(r["letter"])}</a> ‹ <span dir="ltr">{e(r["base"])}</span></nav>\n'
    h += '<main><article class="term">\n'
    h += f'  <p class="en" dir="ltr">{e(r["base"])}' + (f' <span class="abbr">{e(r["abbr"])}</span>' if r["abbr"] else "") + "</p>\n"
    h += f'  <h1 class="ar">{e(r["ar"])}</h1>\n'
    if is_ref:
        tE, tA = r["see_en"].split("; "), (r["see_ar"] or "").split("; ")
        links = []
        for k, t in enumerate(tE):
            x = by_en.get(t)
            label = e(tA[k] if k < len(tA) and tA[k] else t)
            links.append(f'<a href="{rel}terms/{x["slug"]}/">{label}</a>' if x else f"<span>{label}</span>")
        h += f'  <p class="lab">يُعرَّف في المعجم تحت</p>\n  <p class="see">{" ".join(links)}</p>\n'
    else:
        h += f'  <p class="lab">التعريف</p>\n  <p class="df">{e(r["ar_def"])}</p>\n'
        h += f'  <p class="dfen" dir="ltr" lang="en">{e(r["en_def"])}</p>\n'
    aka = r["also_ar"] or r["also_en"]
    if aka:
        h += '  <p class="aka"><span>ويُسمّى أيضًا:</span> ' + " ".join(f"<b>{e(a)}</b>" for a in aka.split("; ")) + "</p>\n"
    h += f'  <p class="src">المصدر: «معجم البيانات والذكاء الاصطناعي»، سدايا · صفحة {ar(r["page"])}</p>\n'
    h += f'  <div class="btns"><button type="button" class="b1" data-copy="{e(r["ar"])}">نسخ المسمّى</button><button type="button" class="b2" data-share="{e(r["slug"])}">مشاركة</button></div>\n'
    h += "</article>\n"
    if rel_terms:
        h += '<h2 class="h2">مصطلحات قريبة</h2>\n<div class="rel">\n'
        for x in rel_terms:
            h += f'  <a href="{rel}terms/{x["slug"]}/"><b>{e(x["ar"])}</b><i dir="ltr">{e(x["base"])}</i></a>\n'
        h += "</div>\n"
    h += "</main>\n"
    h += FOOT.format(rel=rel, pdf=SDAIA_PDF)
    return h


def letter_page(c, items, letters):
    url = BASE + "letters/" + letter_slug(c) + "/"
    rel = "../../"
    title = f"مصطلحات الذكاء الاصطناعي التي تبدأ بحرف {c} · المعجم العربي للذكاء الاصطناعي"
    desc = short(f"{ar(len(items))} مصطلحًا في البيانات والذكاء الاصطناعي تبدأ بحرف {c}، بمسمّياتها العربية من معجم سدايا: " + "، ".join(f"{x['base']} ({x['ar']})" for x in items[:4]))
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": url,
          "isPartOf": {"@type": "DefinedTermSet", "name": "المعجم العربي للذكاء الاصطناعي", "url": BASE}}
    h = HEAD.format(title=e(title), desc=e(desc), url=url, ogtitle=e(title), base=BASE, rel=rel,
                    ld=json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"))
    h += f'<nav class="crumb"><a href="{rel}">المعجم العربي للذكاء الاصطناعي</a> ‹ <span>{e(c)}</span></nav>\n<main>\n'
    h += f'<h1 class="lh">المصطلحات التي تبدأ بحرف <span dir="ltr">{e(c)}</span></h1>\n'
    h += '<nav class="letters" dir="ltr">' + "".join(
        f'<a href="{rel}letters/{letter_slug(x)}/"' + (' class="on"' if x == c else "") + f">{e(x)}</a>" for x in letters) + "</nav>\n"
    h += '<ul class="idx">\n'
    for x in items:
        h += f'  <li><a href="{rel}terms/{x["slug"]}/"><b>{e(x["ar"])}</b><i dir="ltr">{e(x["base"])}' + (f' ({e(x["abbr"])})' if x["abbr"] else "") + "</i></a></li>\n"
    h += "</ul>\n</main>\n"
    h += FOOT.format(rel=rel, pdf=SDAIA_PDF)
    return h


def main():
    rows = load()
    by_en = {r["en"]: r for r in rows}
    for r in rows:
        by_en.setdefault(r["base"], r)
    by_word = defaultdict(list)
    for r in rows:
        for w in r["w"]:
            by_word[w].append(r)

    for d in ("terms", "letters"):
        p = os.path.join(ROOT, d)
        if os.path.isdir(p):
            for name in os.listdir(p):  # keep the skill's A.txt… files
                q = os.path.join(p, name)
                if os.path.isdir(q):
                    shutil.rmtree(q)

    for r in rows:
        p = os.path.join(ROOT, "terms", r["slug"])
        os.makedirs(p, exist_ok=True)
        open(os.path.join(p, "index.html"), "w", encoding="utf-8").write(term_page(r, related(r, rows, by_en, by_word), by_en))

    groups = defaultdict(list)
    for r in rows:
        groups[r["letter"]].append(r)
    letters = sorted(groups, key=lambda c: (c == "0-9", c))
    for c in letters:
        p = os.path.join(ROOT, "letters", letter_slug(c))
        os.makedirs(p, exist_ok=True)
        open(os.path.join(p, "index.html"), "w", encoding="utf-8").write(letter_page(c, groups[c], letters))

    urls = [BASE] + [BASE + "letters/" + letter_slug(c) + "/" for c in letters] + [BASE + "terms/" + r["slug"] + "/" for r in rows]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")

    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")

    llms = f"""# المعجم العربي للذكاء الاصطناعي · Arabic AI Glossary

> The Arabic names and definitions of {len(rows)} data and AI terms, based on SDAIA's Data & AI Glossary (معجم البيانات والذكاء الاصطناعي, Saudi Data & AI Authority). Use it to find the standard Arabic name for an AI term, e.g. Prompt = أمر, Large Language Model (LLM) = نموذج لغوي كبير.

Prepared by Reem Alyami (@curiousreem). Source: third edition (2026) of the glossary, published by SDAIA in collaboration with the King Salman Global Academy for Arabic Language and other partners; all rights reserved to them. Source PDF: {SDAIA_PDF}

## Data

- [Plain-text files by first letter]({BASE}terms/A.txt): one line per term — English | abbreviation | Arabic | Arabic definition | page. Replace A with any letter A–Z.
- [Abbreviations]({BASE}terms/abbreviations.txt): e.g. LLM, RAG, ML.
- [Full data as JSON]({BASE}data/glossary.json) and [CSV]({BASE}data/glossary.csv)

## Pages

- [Search page]({BASE}): search in English or Arabic; `?q=<term>` links straight to results.
- One page per term at {BASE}terms/<english-term-slug>/, e.g. [Prompt]({BASE}terms/prompt/)
- [Browse by letter]({BASE}letters/a/)
- [Claude skill (GitHub)](https://github.com/reemalyami/arabic-ai-glossary)
"""
    open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8").write(llms)
    print(f"{len(rows)} term pages, {len(letters)} letter pages, {len(urls)} URLs in sitemap")


if __name__ == "__main__":
    main()
