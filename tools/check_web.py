#!/usr/bin/env python3
"""Fetch every web-only citation in work/*.final.json (or *.json with --draft) and confirm the quoted Arabic is on the page.

Library quotes are checked offline by validate.py; this covers the few that exist only online."""
import concurrent.futures, glob, html, json, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).resolve().parent.parent
AR = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u200e\u200f\ufeff]')


def norm(s):
    s = AR.sub('', html.unescape(s))
    s = re.sub('[إأآٱا]', 'ا', s).replace('ى', 'ي').replace('ئ', 'ي').replace('ؤ', 'و').replace('ة', 'ه')
    return re.sub(r'[^\u0621-\u064aa-z]+', '', s.lower())


def fetch(u):
    p = subprocess.run(['curl', '-sSL', '--max-time', '40', '-A', 'Mozilla/5.0', '-w', '\n%{http_code}', u], capture_output=True, text=True, errors='replace')
    body, _, code = p.stdout.rpartition('\n')
    return u, code, norm(re.sub(r'<(script|style).*?</\1>|<[^>]+>', ' ', body, flags=re.S))


want = defaultdict(list)
for f in sorted(glob.glob(str(R / 'work/*.final.json'))) or (glob.glob(str(R / 'work/???[0-9].json')) if '--draft' in sys.argv else []):
    for k, n in json.load(open(f, encoding='utf8'))['narrations'].items():
        for g in n.get('gradings', []):
            if 'url' in g['ref']:
                want[g['ref']['url']].append((k, g['who'], g.get('quote', '')))
bad = 0
with concurrent.futures.ThreadPoolExecutor(6) as ex:
    for u, code, text in ex.map(fetch, want):
        for k, who, q in want[u]:
            parts = [norm(x) for x in re.split(r'\.\.\.|…', q) if norm(x)]
            ok = bool(parts) and all(x in text for x in parts)
            bad += not ok
            print('ok ' if ok else 'BAD', k, who, code, u[:110], '' if ok else q[:80])
print(sum(map(len, want.values())), 'web quotes,', bad, 'not confirmed')
