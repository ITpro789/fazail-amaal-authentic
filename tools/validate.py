#!/usr/bin/env python3
"""Machine check of a decisions file. Exit code 1 if anything is wrong."""
import json, re, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import DB, norm
R = Path(__file__).resolve().parent.parent
GOOD, BAD = {'sahih', 'hasan'}, {'weak', 'very_weak', 'fabricated', 'no_basis'}
NOT_GRADERS = ('abd al-hamid', 'abdul hamid', 'abd al-baqi', 'ghuddah', 'sunnah.com')
DROPS = {'weak', 'fabricated', 'disputed', 'unsourced', 'saint_story', 'depends_on_removed',
         'incoherent_remainder', 'factual_error', 'layout'}
squash = lambda s: re.sub(r'\W+', '', norm(s))


def decide(n):
    """The inclusion rule of METHODOLOGY.md section 1, applied mechanically."""
    src = n.get('source') or {}
    g = [x['norm'] for x in n.get('gradings', [])]
    if src.get('coll') in ('bukhari', 'muslim'):
        return 'sahih'
    good, bad = [x for x in g if x in GOOD], [x for x in g if x in BAD]
    if good and bad:
        return 'disputed'
    if bad:
        return 'fabricated' if {'fabricated', 'no_basis'} & set(bad) else 'very_weak' if 'very_weak' in bad else 'weak'
    if good:
        return 'sahih' if 'sahih' in good else 'hasan'
    return 'not_found'


def expand(spec, n):
    if spec == 'all':
        return list(range(1, n + 1))
    out = []
    for p in str(spec).split(','):
        a, _, b = p.strip().partition('-')
        out += range(int(a), int(b or a) + 1)
    return out


def check(path):
    db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    err, warn = [], []
    d = json.load(open(path, encoding='utf8'))
    batch = d['batch']
    ids = re.findall(r'^\[([A-Z]{3}-\d{4})\]', (R / f'work/{batch}.txt').read_text(encoding='utf8'), re.M)
    book = {b['id']: b for b in json.load(open(R / 'data/book.json', encoding='utf8'))['blocks']}
    page = lambda b, p: (db.execute('select txt from page where book=? and pid=?', (b, p)).fetchone() or [None])[0]
    had = lambda c, n: db.execute('select ar,en,grades,url from hadith where coll=? and num=?', (c, str(n))).fetchone()
    N = d['narrations']
    for k, n in N.items():
        if not re.fullmatch(rf'{batch[:3]}-N{batch[3]}\d\d\d?', k):
            err.append(f'{k}: bad id')
        src = n.get('source')
        if src:
            if 'coll' in src:
                if not had(src['coll'], src['num']):
                    err.append(f'{k}: source {src} not in library')
            else:
                t = page(src['book'], src['pid'])
                nxt = page(src['book'], src['pid'] + 1) or ''
                if t is None:
                    err.append(f'{k}: source page missing')
                elif len(squash(src.get('ar', ''))) < 8 or squash(src['ar']) not in squash(t + nxt):
                    err.append(f"{k}: source 'ar' is not on book {src['book']} pid {src['pid']}")
                if not src.get('en') or not src.get('cite'):
                    err.append(f"{k}: source needs 'en' and 'cite'")
        elif n.get('verdict') != 'not_found' and decide(n) in GOOD:
            err.append(f'{k}: accepted without a source')
        for g in n.get('gradings', []):
            w, r = g['who'], g['ref']
            if any(x in w.lower() for x in NOT_GRADERS):
                err.append(f'{k}: {w} is an editor, not a grader')
            if g['norm'] not in GOOD | BAD | {'supporting'}:
                err.append(f"{k}: bad norm {g['norm']}")
            if r.get('book') == 1424 and "arna" in w.lower():
                err.append(f"{k}: book 1424 was graded by al-Arna'ut's students, not by him; use 'The al-Risalah editors of al-Mustadrak' with norm supporting")
            if w.lower() in ('al-hakim', 'hakim') and g['norm'] in GOOD:
                err.append(f'{k}: al-Hakim alone is only supporting (add al-Dhahabi as the grader if he agreed)')
            if 'book' in r:
                t = page(r['book'], r['pid'])
                q = squash(g.get('quote', ''))
                if t is None or len(q) < 4 or q not in squash(t + (page(r['book'], r['pid'] + 1) or '')):
                    err.append(f"{k}: quote for {w} is not on book {r['book']} pid {r['pid']}")
            elif 'coll' in r:
                h = had(r['coll'], r['num'])
                if not h:
                    err.append(f'{k}: grading ref {r} missing')
                elif g.get('quote'):
                    if squash(g['quote']) not in squash(h[0]):
                        err.append(f'{k}: quote for {w} not in {r}')
                else:
                    G = json.loads(h[2]); base = w.split(' (')[0].lower()
                    # a plain entry ("Zubair Ali Zai") replaces the one from an edition ("... (Darussalam ed.)")
                    m = [y for x, y in G if x.lower() == base] or [y for x, y in G if x.split(' (')[0].lower() == base]
                    if not m:
                        err.append(f'{k}: {r} has no grading by {w} in the library')
                    else:
                        low = ' '.join(m).lower()
                        isbad = bool(re.search(r"da.?if|munkar|mawdu|shadh|batil", low)) and 'lighair' not in low
                        if isbad and g['norm'] in GOOD or not isbad and g['norm'] in BAD:
                            err.append(f"{k}: {w} says {m} at {r}, but norm is {g['norm']}")
            elif 'url' in r:
                warn.append(f'{k}: web-only citation {r["url"]}')
                if not g.get('quote'):
                    err.append(f'{k}: web citation needs a quote')
        v = decide(n)
        if n.get('verdict') != v:
            err.append(f"{k}: verdict '{n.get('verdict')}' but the gradings give '{v}'")
        if v in GOOD and n.get('fidelity') not in ('matches', 'minor', 'differs'):
            err.append(f'{k}: fidelity missing')
        if n.get('fidelity') == 'differs' and not n.get('fidelity_note'):
            err.append(f'{k}: fidelity_note missing')
    used = set()
    for i in ids:
        if i not in d['blocks']:
            err.append(f'{i}: no decision'); continue
        n = len(book[i]['s']); seen = []
        for p in d['blocks'][i]:
            try:
                seen += expand(p['s'], n)
            except Exception as e:
                err.append(f'{i}: bad s {p}')
            if ('drop' in p) == ('role' in p):
                err.append(f'{i}: each piece needs exactly one of role/drop')
            if 'drop' in p and (p['drop'] not in DROPS or not p.get('why')):
                err.append(f'{i}: bad drop {p}')
            if p.get('role') == 'verse':
                m = re.fullmatch(r'(\d+):(\d+)(?:-(\d+))?', p.get('quran', ''))
                if not m or not db.execute('select 1 from quran where s=? and a=?', (int(m[1]), int(m[3] or m[2]))).fetchone():
                    err.append(f'{i}: bad verse reference {p.get("quran")}')
            elif 'role' in p and p['role'] not in ('heading', 'narration', 'commentary'):
                err.append(f'{i}: bad role')
            if p.get('role') == 'narration' and not p.get('needs'):
                err.append(f'{i}: narration piece without needs')
            for x in p.get('needs', []):
                used.add(x)
                if x not in N:
                    err.append(f'{i}: unknown narration {x}')
        if sorted(seen) != list(range(1, n + 1)):
            err.append(f'{i}: sentences covered {sorted(seen)} but block has 1-{n}')
        if book[i]['type'] == 'arabic' and any(p.get('role') == 'commentary' for p in d['blocks'][i]):
            err.append(f'{i}: arabic block needs a verse, a narration or a drop')
    if str(path).endswith('.final.json'):
        rv = Path(str(path).replace('.final.json', '.review.json'))
        r = json.load(open(rv, encoding='utf8'))['narrations'] if rv.exists() else {}
        for k in N:
            e = r.get(k, {})
            if e.get('result') not in ('confirmed', 'corrected', 'overturned', 'added') or len(e.get('checked', '')) < 12:
                err.append(f'{k}: no usable entry in {rv.name}')
            elif e['result'] != 'confirmed' and not e.get('change'):
                err.append(f"{k}: review says {e['result']} but not what changed")
    for i in d['blocks']:
        if i not in ids:
            err.append(f'{i}: not in this batch')
    for k in N:
        if k not in used:
            warn.append(f'{k}: never used by a block')
    return d, err, warn


if __name__ == '__main__':
    bad = 0
    for p in sys.argv[1:]:
        d, err, warn = check(p)
        ok = sum(decide(n) in GOOD for n in d['narrations'].values())
        for e in err: print('ERROR', e)
        for w in warn: print('warn ', w)
        print(f"{d['batch']}: {len(d['narrations'])} narrations, {ok} accepted, {len(err)} errors")
        bad += bool(err)
    sys.exit(bool(bad))
