#!/usr/bin/env python3
"""Look for objections that both agents missed.

For every accepted narration outside al-Bukhari and Muslim, find the pages of the grading books (and the entries of the
hadith collections) that carry the same Arabic text, and print any wording of weakness near it that the record does not
already mention. The output is a list of leads for a person or agent to read, not a verdict.

  dissent_scan.py BATCH...      reads work/<BATCH>.final.json, or work/<BATCH>.json if there is none yet
"""
import json, re, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import DB, norm, toks
from validate import GOOD, decide
R = Path(__file__).resolve().parent.parent
# books whose whole content is rejected material: being in them is the objection
WEAK = {12762: 'al-Albani, al-Da\'ifah', 179: 'al-Albani, Da\'if al-Targhib', 1663: 'al-Albani, Da\'if al-Jami\'', 1148: 'al-Albani, Da\'if al-Nasa\'i', 1216: 'al-Albani, Da\'if al-Tirmidhi',
        1346: 'al-Albani, Da\'if al-Adab', 5914: 'al-Albani, Da\'if Abi Dawud', 882: 'Ibn al-Jawzi, al-Mawdu\'at', 7351: 'Ibn al-Jawzi, al-\'Ilal', 1432: 'Ibn \'Arraq', 2671: 'al-Shawkani', 6068: 'al-Dhahabi, Talkhis al-Mawdu\'at'}
# editions and works that grade: the objection is in a footnote or beside the text
GRADED = {25794: 'al-Arna\'ut, Musnad', 1729: 'al-Arna\'ut, Ibn Hibban', 117359: 'al-Arna\'ut, Abu Dawud', 98138: 'al-Arna\'ut, Ibn Majah', 1363: 'al-Arna\'ut, Tirmidhi', 333: 'al-Shathri, Ibn Abi Shaybah',
          12520: 'Husayn Salim Asad, Abu Ya\'la', 21795: 'Husayn Salim Asad, Darimi', 641: 'al-Albani on Ibn Hibban', 21659: 'al-Albani, Jami\'', 8360: 'al-Albani, Mishkat', 1446: 'Ibn Khuzaymah/al-A\'zami',
          61: 'al-Haythami', 21550: 'al-\'Iraqi', 23177: 'al-Sakhawi', 9576: 'al-\'Ajluni', 2266: 'al-Hakim/al-Dhahabi', 1424: 'al-Hakim, ed.', 7895: 'al-Tirmidhi', 22592: 'al-Albani, Irwa\'', 21601: 'Ibn Hajar, Talkhis',
          7861: 'al-Bayhaqi', 6829: 'Jala\' al-Afham', 1956: 'al-Nawawi, Adhkar', 22804: 'Ibn Hajar, Matalib'}
BAD = re.compile(r'(?<!غير )(?<!ليس ب)(ضعيف|ضعفه|ضعفوه|منكر الحديث|حديث منكر|منكر جدا|هذا منكر|موضوع|باطل|لا يصح|لم يصح|لا يثبت|لم يثبت|واه |شاذ|منقطع|انقطاع|مرسل|معضل|لا اصل|معلول|اعله|مضطرب|مجهول|متروك|غريب لا نعرفه)')
# "sound through its other routes, though this isnad is weak" is not an objection to the text
FINE = re.compile(r'(صحيح لغيره|حسن لغيره|حديث صحيح|حديث حسن|صحيح بشواهده|حسن بشواهده|صحيح بطرقه|حسن بطرقه|حديث قوي|حسن صحيح)')
db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
STOP = set(toks('حدثنا اخبرنا عن قال قالت بن ابن ابي ابو ابا رسول الله صلي عليه وسلم النبي ان انه رضي عنه عنها سمعت يقول قالا انبانا ثنا نا عز وجل عبد'))


def phrases(ar):
    """Runs of four words from the text itself (not the chain), rarest-looking first."""
    w = toks(re.sub(r'صلى الله عليه وسلم|ﷺ', ' ', ar)); w = [x for x in w if not x.isdigit()]
    chain = [i for i, x in enumerate(w[:-6]) if x in ('حدثنا', 'اخبرنا', 'حدثني', 'انبانا')]
    w = w[(chain[-1] + 4 if chain else 0):]
    said = next((i for i, x in enumerate(w) if x in ('النبي', 'رسول') and i < len(w) * .6), None)
    if said is not None and len(w) - said > 8:
        w = w[said:]                # skip the narrators' names, which match unrelated hadiths
    p = [(i, w[i:i + 4]) for i in range(max(0, len(w) - 3))]
    p = [' '.join(x) for i, x in p if sum(y not in STOP for y in x) >= 3]
    step = max(1, len(p) // 14)
    return p[::step][:16], w


def scan(k, n):
    ps, _ = phrases(n['_ar'])
    if len(ps) < 1:
        return [('?', '', 'text too short to scan: check by hand')]
    hit = defaultdict(set)
    for p in ps:
        for (rid,) in db.execute('select rowid from pfts where pfts match ? limit 400', (f'"{p}"',)):
            hit[rid].add(p)
    known = json.dumps(n.get('gradings', []), ensure_ascii=False) + (n.get('fidelity_note') or '') + (n.get('note') or '')
    seen = {(g['ref'].get('book'), g['ref'].get('pid')) for g in n.get('gradings', [])}
    need = 1 if len(ps) <= 3 else 2 if len(ps) <= 7 else 3
    out = []
    for rid, h in hit.items():
        if len(h) < need:
            continue
        b, pid, part, pno, txt = db.execute('select book,pid,part,pno,txt from page where rid=?', (rid,)).fetchone()
        if (b, pid) in seen or b not in WEAK and b not in GRADED:
            continue
        t = norm(txt); at = t.find(max(h, key=len)); at = max(at, 0)
        if b in WEAK:
            near = t[max(0, at - 250):at + 350]
            out.append((WEAK[b], f'{b}/{pid}', near)); continue
        # a footnote number may put the verdict at the page end, so look at the footnotes as well as the lines around the text
        zone = t[max(0, at - 200):at + 700] + ' ## ' + t[at + 700:][-1500:]
        m = [x for x in BAD.finditer(zone) if not FINE.search(zone[max(0, x.start() - 90):x.start()])]
        if m:
            s = m[0].start()
            out.append((GRADED[b], f'{b}/{pid}', zone[max(0, s - 110):s + 150]))
    # entries of the same text in the collections, with their graders
    for p in ps[:10]:
        for coll, num, g in db.execute('select h.coll,h.num,h.grades from hfts t join hadith h on h.rid=t.rowid where hfts match ? limit 40', (f'ar:"{p}"',)):
            hit[(coll, num, g)].add(p)
    for key, h in hit.items():
        if isinstance(key, tuple) and len(h) >= need:
            for who, gr in json.loads(key[2]):
                if re.search(r"da.?if|weak|munkar|maw|shadh|very", gr, re.I) and not (who in known and key[1] in known):
                    out.append((who, f'{key[0]}:{key[1]}', gr))
    return out


def main():
    total = 0
    for B in sys.argv[1:]:
        f = R / f'work/{B}.final.json'
        f = f if f.exists() else R / f'work/{B}.json'
        d = json.load(open(f, encoding='utf8'))
        for k, n in d['narrations'].items():
            s = n.get('source') or {}
            if decide(n) not in GOOD or s.get('coll') in ('bukhari', 'muslim'):
                continue
            n['_ar'] = s['ar'] if 'ar' in s else db.execute('select ar from hadith where coll=? and num=?', (s['coll'], str(s['num']))).fetchone()[0]
            leads = scan(k, n)
            by = Counter(x[0] for x in leads); shown = Counter()
            print(f"\n=== {k} {n['title']} | accepted by: {'; '.join(g['who'] for g in n['gradings'] if g['norm'] in GOOD)}")
            for who, where, txt in leads:
                shown[who] += 1
                if shown[who] <= 3:
                    total += 1
                    print(f'  - {who} [{where}] {re.sub(chr(10), " ", txt)}')
            for who, c in by.items():
                if c > 3:
                    print(f'  ({who}: {c - 3} more pages)')
    print(f'\n{total} leads')


if __name__ == "__main__":
    main()
