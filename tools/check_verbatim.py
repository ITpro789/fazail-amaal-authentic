#!/usr/bin/env python3
"""Prove extraction lost nothing: compare every Latin word, page by page, with pdftotext."""
import json, re, subprocess, sys
from collections import Counter
src, js = sys.argv[1:3]
txt = subprocess.run(['pdftotext', '-raw', src, '-'], capture_output=True).stdout.decode('utf8').split('\f')
norm = lambda s: re.findall(r"[A-Za-z0-9]+", s)
blocks = json.load(open(js, encoding='utf8'))['blocks']
have = Counter(w for b in blocks if b['type'] != 'arabic' for w in norm(b['text']))
want = Counter()
for i, t in enumerate(txt):
    lines = t.split('\n')
    if i < 5 or sum(bool(re.search(r'\.{6,}', l)) for l in lines) >= 3:
        continue
    for l in lines:
        if 'www.islamicbulletin.org' in l or re.fullmatch(r"\s*(\d+ )?(Fazaail-e-Aa’maal Abridged|Virtues of [\w -]+|Stories of the Sahaabah \(Radiyallahu Anhum\))( \d+)?\s*", l) or re.fullmatch(r'\s*\d{1,3}\s*', l):
            continue
        want.update(norm(l))
miss, extra = want - have, have - want
print('words in PDF body', sum(want.values()), 'extracted', sum(have.values()))
print('missing', sum(miss.values()), miss.most_common(40))
print('extra', sum(extra.values()), extra.most_common(40))
