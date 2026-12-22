#!/usr/bin/env python3
"""Show what the early hadith critics said about each accepted narration outside al-Bukhari and Muslim.

Looks for the text in the works on hidden defects (Ibn Abi Hatim, al-Daraqutni, al-Tirmidhi's 'Ilal, al-'Uqayli, Ibn 'Adi and others)
and in al-Musnad al-Musannaf al-Mu'allal, which lists the critics' remarks under each hadith. Prints leads to be read, not verdicts.

  critics_scan.py BATCH...
"""
import json, re, sqlite3, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import DB, norm
from validate import GOOD, decide
import dissent_scan as D
R = Path(__file__).resolve().parent.parent
NAME = {int(k): v['en'] for k, v in json.load(open(R / 'data/library.json', encoding='utf8')).items()}
MUALLAL = 16953
BOOKS = (MUALLAL, 1350, 9082, 13131, 26075, 13041, 12579, 7351, 882, 5923, 5922, 11428)
FAULT = re.compile(r'خطا|وهم|الصواب|الصحيح عن|الصحيح مرسل|الصحيح موقوف|المرسل|مرسل|مرسلا|موقوف|موقوفا|اصح|اشبه|غير محفوظ|ليس بمحفوظ|منكر|باطل|ضعيف|لا يصح|لا يثبت|لا يتابع|مضطرب|منقطع|لم يسمع|موضوع|كذب|لا اصل|غريب|تفرد|خالف|مجهول')
db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
page = lambda b, p: (db.execute('select txt from page where book=? and pid=?', (b, p)).fetchone() or [''])[0]
START = re.compile(r'^\s*(?:⦗[٠-٩]+⦘\s*)?[٠-٩]{1,5} - ', re.M)


def remarks(pid, at_text):
    """The critics' lines under one hadith of al-Musnad al-Mu'allal, which may run over several pages."""
    t = page(MUALLAL, pid); starts = [m.start() for m in START.finditer(t)]
    out, first = [], True
    for q in range(pid, pid + 9):
        t = page(MUALLAL, q)
        s = [m.start() for m in START.finditer(t)]
        if first:
            key = at_text.split()[0]
            pos = next((m.start() for m in re.finditer(r'\S+', t) if norm(m[0]) == key and norm(t[m.start():m.start() + 200]).startswith(at_text)), 0)
            end = next((x for x in s if x > pos), len(t)); part = t[pos:end]; stop = end < len(t); first = False
        else:
            end = s[0] if s else len(t); part = t[:end]; stop = end < len(t)
        out += [f'[{MUALLAL}/{q}] ' + re.sub(r'\s+', ' ', l) for l in part.split('\n') if FAULT.search(norm(l)) and re.search(r'قال|سئل|سالت|قلت|اخرجه', norm(l))]
        if stop:
            break
    return out


def scan(n):
    ps, _ = D.phrases(n['_ar'])
    hit = defaultdict(set)
    for p in ps:
        for (rid, b, pid) in db.execute(f'select p.rid,p.book,p.pid from pfts f join page p on p.rid=f.rowid where pfts match ? and p.book in ({",".join(map(str, BOOKS))}) limit 300', (f'"{p}"',)):
            hit[(b, pid)].add(p)
    need = 1 if len(ps) <= 4 else 2
    out = []
    for (b, pid), h in sorted(hit.items(), key=lambda x: (BOOKS.index(x[0][0]), -len(x[1]))):
        if len(h) < need:
            continue
        best = max(h, key=len)
        if b == MUALLAL:
            r = remarks(pid, best)
            if r:
                out.append((b, pid, r))
        else:
            t = norm(page(b, pid)); at = max(t.find(best), 0); z = t[max(0, at - 500):at + 900]
            if FAULT.search(z):
                out.append((b, pid, [z]))
    return out


def main():
    for B in sys.argv[1:]:
        f = R / f'work/{B}.final.json'; f = f if f.exists() else R / f'work/{B}.json'
        for k, n in json.load(open(f, encoding='utf8'))['narrations'].items():
            s = n.get('source') or {}
            if decide(n) not in GOOD or s.get('coll') in ('bukhari', 'muslim'):
                continue
            n['_ar'] = s['ar'] if 'ar' in s else db.execute('select ar from hadith where coll=? and num=?', (s['coll'], str(s['num']))).fetchone()[0]
            cite = s.get('cite') or f"{s['coll']} {s['num']}"
            print(f"\n=== {k} {n['title']} | {cite} | accepted by: {'; '.join(g['who'] for g in n['gradings'] if g['norm'] in GOOD)}")
            seen, told = defaultdict(int), set()
            for b, pid, r in scan(n):
                r = [l for l in r if l not in told]; told.update(r)
                if not r:
                    continue
                seen[b] += 1
                if seen[b] <= (4 if b == MUALLAL else 2):
                    print(f'  - {NAME[b]} [{b}/{pid}]')
                    for l in r[:14]:
                        print('      ' + l.replace('\n', ' ')[:1400])


if __name__ == '__main__':
    main()
