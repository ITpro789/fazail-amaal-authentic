#!/usr/bin/env python3
"""List characters in data/app_book.json that the bundled fonts cannot draw. Needs fonttools."""
import collections, glob, json, unicodedata
from pathlib import Path
from fontTools.ttLib import TTFont
R = Path(__file__).resolve().parent.parent
F = {Path(f).stem: set(TTFont(f).getBestCmap()) for f in glob.glob(str(R / 'android/app/src/main/res/font/*'))}
d = json.load(open(R / 'data/app_book.json', encoding='utf8'))
use = {k: collections.Counter() for k in ('amiri', 'literata', 'amiri_quran')}
for n in d['narrations'].values():
    use['amiri'].update(n['ar']); use['literata'].update(n['en'] + n['note'] + n['title'])
    for g in n['gradings']:
        use['amiri'].update(g['quote'])
for b in (b for c in d['chapters'] for s in c['sections'] for b in s['blocks']):
    use['literata'].update(b['text']); use['amiri_quran'].update(b.get('v', {}).get('ar', ''))
for f, c in use.items():
    print(f, [(f'U+{ord(x):04X}', x, k, unicodedata.name(x, '?')) for x, k in c.most_common() if ord(x) not in F[f] and not x.isspace()])
