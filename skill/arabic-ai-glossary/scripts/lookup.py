#!/usr/bin/env python3
"""Look up official Arabic AI/data terms from SDAIA's Data & AI Glossary.

Usage:
  python3 lookup.py "prompt engineering" LLM "تعلم الآلة"   # look up terms (English, abbreviation or Arabic)
  python3 lookup.py --scan draft.txt                         # list glossary terms that appear in an English text
  python3 lookup.py --defs "fine tuning"                     # include full definitions

Only the Python standard library is used. The glossary file sits next to this folder.
"""
import csv, os, re, sys, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'glossary.csv')
if not os.path.exists(DATA):  # inside the GitHub repo, the glossary lives in data/
    DATA = os.path.join(HERE, '..', '..', '..', 'data', 'glossary.csv')


def norm(s):
    s = (s or '').lower()
    s = re.sub(r'[\u064B-\u0652\u0670\u0640]', '', s)
    s = re.sub('[أإآٱ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    s = re.sub(r"[’'\"“”«»().,:;!?\-–—_/\\]+", ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def toks(s):
    return [w[2:] if len(w) > 3 and w.startswith('ال') else w for w in s.split()]


def load():
    with open(DATA, encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        base = re.sub(r'\s*\(' + re.escape(r['abbreviation']) + r'\)\s*$', '', r['english']) if r['abbreviation'] else r['english']
        r['_en'] = norm(base); r['_ab'] = norm(r['abbreviation']); r['_ar'] = norm(r['arabic'])
        r['_ten'] = toks(r['_en']); r['_tar'] = toks(r['_ar'])
        r['_aka'] = norm(r['also_called_en'] + ' ' + r['also_called_ar'])
    return rows


def score(r, n):
    s = 0
    qs = ' '.join(toks(n))
    for f in (r['_en'], r['_ab'], r['_ar']):
        if not f:
            continue
        if f == n: s = max(s, 100)
        elif f.startswith(n): s = max(s, 80 - min(len(f) - len(n), 30) / 2)
        elif (' ' + f).find(' ' + n) >= 0: s = max(s, 60)
        elif len(n) > 3 and n in f: s = max(s, 45)
    if qs and (qs == ' '.join(r['_tar']) or qs == ' '.join(r['_ten'])): s = max(s, 95)
    if not s:
        qt = toks(n)
        for ft in (r['_ten'], r['_tar']):
            if qt and all(any(b.startswith(a) for b in ft) for a in qt):
                s = max(s, 50 - min(len(ft), 20) / 2)
    if not s and n and n in r['_aka']: s = 40
    if s and r['see_en']: s -= 5
    return s


def show(r, rows, defs):
    by_en = {x['english']: x for x in rows}
    line = f"- {r['english']}"
    line += f"  →  {r['arabic']}"
    if r['abbreviation']: line += f"   [abbr: {r['abbreviation']}]"
    line += f"   (p. {r['page']})"
    print(line)
    if r['see_en']:
        for t in r['see_en'].split('; '):
            tgt = by_en.get(t)
            if tgt:
                print(f"    cross-reference → use the main entry: {tgt['english']}  →  {tgt['arabic']}  (p. {tgt['page']})")
    if r['also_called_ar'] or r['also_called_en']:
        print(f"    also called: {r['also_called_en']} / {r['also_called_ar']}")
    if defs and not r['see_en']:
        print(f"    AR: {r['arabic_definition']}")
        print(f"    EN: {r['english_definition']}")


def lookup(rows, terms, defs, k):
    for t in terms:
        n = norm(t)
        res = sorted(((score(r, n), r) for r in rows), key=lambda x: (-x[0], len(x[1]['english'])))
        res = [r for s, r in res if s > 0][:k]
        print(f"## {t}")
        if not res:
            print("- not in the SDAIA glossary (no match). Say so, and do not invent an 'official' term.")
        exact = [r for r in res if score(r, n) >= 95]
        for r in (exact or res):
            show(r, rows, defs)
        print()


def stem_pattern(key):
    ws = key.split()
    last = re.sub(r'(ing|ed|es|s)$', '', ws[-1])
    if len(last) < 3:
        last = ws[-1]
    return r'(?<![a-z0-9])' + r'\s+'.join(map(re.escape, ws[:-1] + [last])) + r'[a-z]*(?![a-z0-9])'


def scan(rows, text):
    words = norm(text)
    found = {}
    for r in sorted(rows, key=lambda r: len(r['english']), reverse=True):
        hit = len(r['_en']) > 2 and re.search(stem_pattern(r['_en']), words)
        ab = r['abbreviation']
        if not hit and ab and len(ab) > 1:
            hit = re.search(r'(?<![A-Za-z0-9])' + re.escape(ab) + r's?(?![A-Za-z0-9])', text)
        if hit and not r['see_en']:
            found[r['english']] = r
    # one entry per abbreviation: keep the shortest name
    by_ab = {}
    for k, r in list(found.items()):
        ab = r['abbreviation']
        if ab:
            if ab in by_ab and len(by_ab[ab]) <= len(k):
                del found[k]; continue
            if ab in by_ab:
                found.pop(by_ab[ab], None)
            by_ab[ab] = k
    # keep the longest terms when one is contained in another (e.g. "neural network" inside "deep neural network")
    keys = sorted(found, key=len, reverse=True)
    kept = []
    for k in keys:
        if not any(found[k]['_en'] in found[o]['_en'] and k != o for o in kept):
            kept.append(k)
    for k in sorted(kept):
        show(found[k], rows, False)
    if not kept:
        print('No glossary terms found.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('terms', nargs='*')
    ap.add_argument('--scan', help='path of an English text file to scan for glossary terms')
    ap.add_argument('--defs', action='store_true', help='print definitions')
    ap.add_argument('-k', type=int, default=5, help='max matches per term')
    a = ap.parse_args()
    rows = load()
    if a.scan:
        scan(rows, open(a.scan, encoding='utf-8').read())
    if a.terms:
        lookup(rows, a.terms, a.defs, a.k)
    if not a.scan and not a.terms:
        ap.print_help()
