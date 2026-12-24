# -*- coding: utf-8 -*-
"""Commons file-namespace search via HTML page (fallback while API is rate limited)."""
import os, json, time, re, sys, html, urllib.parse, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'htmlsearch'); os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers.update({'User-Agent':'Mozilla/5.0 (compatible; henan-guide-research/1.0; educational photo audit; low frequency)'})
def search(term, limit=20):
    u = 'https://commons.wikimedia.org/w/index.php'
    for i in range(3):
        try:
            r = S.get(u, params={'search': term, 'ns6': '1', 'limit': str(limit), 'title': 'Special:Search'}, timeout=30)
            if r.status_code == 200: return r.text
            print('   HTTP', r.status_code, 'wait'); time.sleep(20)
        except Exception as e:
            print('   ERR', type(e).__name__); time.sleep(10)
    return ''
def parse(h):
    out = []
    for m in re.finditer(r'class="mw-search-result-heading"[^>]*>\s*<a href="(/wiki/File:[^"#]+)"[^>]*title="([^"]+)"', h):
        t = html.unescape(m.group(2)); out.append({'title': t, 'path': m.group(1)})
    if not out:
        for m in re.finditer(r'href="(/wiki/File:[^"#?]+)"', h):
            p = urllib.parse.unquote(m.group(1)); t = p.replace('/wiki/', '').replace('_', ' ')
            if t not in [x['title'] for x in out]: out.append({'title': t, 'path': m.group(1)})
    return out
terms = sys.argv[1:] or ['\u6bd4\u5e72\u5e99','\u592a\u660a\u9675','\u4e8c\u4e03\u7eaa\u5ff5\u5854','\u4e8c\u91cc\u5934','\u6d1b\u9633\u535a\u7269\u9986','\u5c71\u9655\u7518\u4f1a\u9986']
for term in terms:
    h = search(term); res = parse(h)
    json.dump({'term': term, 'results': res, 'htmlBytes': len(h), 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, open(os.path.join(OUT, term.replace(' ', '_').encode('unicode_escape').decode() + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('== %s -> %d (%d bytes)' % (term.encode('unicode_escape').decode(), len(res), len(h)), flush=True)
    for x in res[:12]: print('   ' + x['title'][:100].encode('unicode_escape').decode()[:150])
    time.sleep(3)
