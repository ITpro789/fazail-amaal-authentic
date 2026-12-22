#!/usr/bin/env python3
"""A second, looser look at the early critics, for remarks that critics_scan.py misses.

The critics often quote only the opening words of a hadith, or quote it from memory, so an exact phrase search fails. This splits their
works into entries and compares each entry with the accepted narrations outside al-Bukhari and Muslim by their rarer words, in any
order. Entries that the project's record already mentions are left out. Prints leads to be read, not verdicts.

  critics_loose.py [BATCH...]      all reviewed sections if none is named
"""
import glob, json, math, re, sqlite3, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import DB, norm, toks
from validate import GOOD, decide
from critics_scan import FAULT, NAME
import dissent_scan as D
R = Path(__file__).resolve().parent.parent
BOOKS = {9082: r'^\s*[٠-٩\d]+\s*-', 1350: r'^\s*[٠-٩\d]+\s*(?:/\s*\w+\s*)?-', 26075: r'(?=قلت|سألته|وسئل|حَدَّثَ|\n)', 13131: r'^\s*[٠-٩\d]+\s*-'}
db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)


def fold(w):
    w = w.replace('ء', '').replace('و', '').replace('ا', '')       # spelling of hamza and long vowels varies between editions
    return re.sub(r'^(ل|ف|ب|ك)(?=\w{3})', '', w) if len(w) > 4 else w


def entries():
    for b, pat in BOOKS.items():
        for pid, txt in db.execute('select pid,txt from page where book=? order by pid', (b,)):
            t = re.sub('[\u064b-\u065f\u0670]', '', txt)
            cut = [0] + [m.start() for m in re.finditer(pat, t, re.M)] if b != 26075 else [0]
            for i, a in enumerate(cut):
                e = t[a:cut[i + 1] if i + 1 < len(cut) else len(t)]
                if len(e) > 40:
                    yield b, pid, e


def main():
    want = sys.argv[1:]
    N = {}
    for f in sorted(glob.glob(str(R / 'work/*.final.json'))):
        if want and Path(f).name.split('.')[0] not in want:
            continue
        for k, n in json.load(open(f, encoding='utf8'))['narrations'].items():
            s = n.get('source') or {}
            if decide(n) not in GOOD or s.get('coll') in ('bukhari', 'muslim'):
                continue
            ar = s['ar'] if 'ar' in s else db.execute('select ar from hadith where coll=? and num=?', (s['coll'], str(s['num']))).fetchone()[0]
            _, w = D.phrases(ar)
            N[k] = (n, [fold(x) for x in w if x not in D.STOP and len(x) > 2])
    E = [(b, pid, e, [fold(x) for x in toks(e) if x not in D.STOP and len(x) > 2]) for b, pid, e in entries()]
    df = Counter(x for *_, w in E for x in set(w)); idf = lambda x: math.log(len(E) / (1 + df[x]))
    inv = {}
    for i, (*_, w) in enumerate(E):
        for x in set(w):
            inv.setdefault(x, []).append(i)
    total = 0
    for k, (n, w) in N.items():
        rec = json.dumps(n, ensure_ascii=False); W = set(w); score = Counter()
        for x in W:
            if 0 < df[x] < 900:
                for i in inv[x]:
                    score[i] += idf(x)
        out = []
        for i, s in score.most_common(12):
            b, pid, e, ew = E[i]
            best = 0            # the strongest run of five words of the entry, four of them (or three rare ones) from our text
            for j in range(max(1, len(ew) - 4)):
                z = [x for x in dict.fromkeys(ew[j:j + 5]) if x in W]
                if len(z) >= 4 or len(z) == 3 and min(df[x] for x in z) < 12:
                    v = sum(idf(x) for x in z)
                    if v > best:
                        best, common = v, z
            if best > 15 and not re.search(rf'\b{pid}\b', rec) and FAULT.search(norm(e)):
                at = norm(e); j = min((at.find(x) for x in toks(e) if fold(x) in common and at.find(x) >= 0), default=0)
                out.append((best, b, pid, re.sub(r'\s+', ' ', e)[max(0, j - 120):j + 700]))
        for s, b, pid, e in sorted(out, key=lambda x: -x[0])[:3]:
            total += 1
            print(f"\n{k} {n['title'][:80]}\n  {NAME[b]} [{b}/{pid}] {s:.0f}\n  {e}")
    print(f'\n{total} leads for {len(N)} narrations', file=sys.stderr)


if __name__ == '__main__':
    main()
