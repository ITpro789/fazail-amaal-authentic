#!/usr/bin/env python3
"""Look things up in the offline reference library (ref.db). See docs/METHODOLOGY.md.

  ref.py en  "words in english"   [-n 6] [-c bukhari,muslim]   English hadith search
  ref.py ar  "كلمات عربية"          [-n 6] [-c ...]              Arabic hadith-collection search
  ref.py bk  "كلمات عربية"          [-n 8] [-b 9442,12762]       search inside the scholars' books
  ref.py pg  BOOK PID [N]          print a book page (and N following pages)
  ref.py h   COLL NUM              one hadith in full with its gradings
  ref.py sn  COLL NUM              the same by its sunnah.com number (Muslim is numbered differently in the dataset)
  ref.py q   "english words" | S:A[-B]                         Qur'an
  ref.py books                     list the scholars' books
Several queries can be run at once by separating them with a lone  +  argument.
"""
import json, os, re, sqlite3, sys
DB = os.environ.get('REF_DB', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ref.db'))      # not in the repository: about 1.3 GB
DIA = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u200e\u200f\ufeff]')


def norm(s):
    s = DIA.sub('', s)
    s = re.sub('[إأآٱا]', 'ا', s).replace('ى', 'ي').replace('ئ', 'ي').replace('ؤ', 'و').replace('ة', 'ه')
    return s.replace('ﷺ', 'صلي الله عليه وسلم')


def toks(s):
    return re.findall(r'\w+', norm(s))


def snippet(txt, words, width=420):
    n = norm(txt)
    best, bi = -1, 0
    pos = [m.start() for w in words for m in re.finditer(re.escape(w), n)]
    for p in pos:
        sc = len({w for w in words if n.find(w, p, p + width) >= 0})
        if sc > best:
            best, bi = sc, p
    r = bi / max(1, len(n)) * len(txt)          # map back to the original (with vowels)
    a = max(0, int(r) - 80)
    return re.sub(r'\s+', ' ', txt[a:a + int(width * 1.5)])


def search(db, tab, col, q, n, where='', args=()):
    w = toks(q) if col != 'en' else [x for x in re.findall(r"[A-Za-z]+", q) if len(x) > 2]
    f = '{' + col + '} : ' if tab == 'hfts' else ''
    seen, out = set(), []
    for op in (' ', ' OR '):
        m = f + '(' + op.join(f'"{x}"' for x in w) + ')'
        j = 'hadith h' if tab == 'hfts' else 'page h'
        sql = f'select h.* from {tab} t join {j} on h.rid=t.rowid where {tab} match ? {where} order by bm25({tab}) limit ?'
        for r in db.execute(sql, (m, *args, n)):
            if r[0] not in seen and len(out) < n:
                seen.add(r[0]); out.append(r)
        if len(out) >= n:
            break
    return w, out


def show_h(r, full=False, words=()):
    _, coll, num, an, ar, en, g, url = r
    print(f'## {coll}:{num}  {url or ""}')
    print('   GRADES', '; '.join(f'{a}: {b}' for a, b in json.loads(g)) or '(none in dataset)')
    en = re.sub(r'\s+', ' ', en or '')
    print('   EN', en if full else en[:500])
    print('   AR', ar if full else ar[-420:])


def run(db, a):
    cmd, *a = a
    opt = {'-n': 6, '-c': None, '-b': None}
    pos = []
    while a:
        x = a.pop(0)
        if x in opt:
            opt[x] = a.pop(0)
        else:
            pos.append(x)
    n = int(opt['-n'])
    if cmd in ('en', 'ar'):
        w, args = '', ()
        if opt['-c']:
            c = opt['-c'].split(','); w = f"and h.coll in ({','.join('?' * len(c))})"; args = tuple(c)
        _, rows = search(db, 'hfts', cmd, pos[0], n, w, args)
        for r in rows:
            show_h(r)
    elif cmd == 'bk':
        w, args = '', ()
        if opt['-b']:
            b = opt['-b'].split(','); w = f"and h.book in ({','.join('?' * len(b))})"; args = tuple(int(x) for x in b)
        words, rows = search(db, 'pfts', 'txt', pos[0], n, w, args)
        for _, b, pid, part, pno, txt in rows:
            t = db.execute('select title,author from book where id=?', (b,)).fetchone()
            print(f'## book {b} pid {pid} | {t[0]} ({t[1]}) vol {part} p.{pno}\n   {snippet(txt, words)}')
    elif cmd == 'pg':
        b, p, k = int(pos[0]), int(pos[1]), int(pos[2]) if len(pos) > 2 else 0
        for r in db.execute('select pid,part,pno,txt from page where book=? and pid between ? and ?', (b, p, p + k)):
            print(f'## book {b} pid {r[0]} vol {r[1]} p.{r[2]}  https://shamela.ws/book/{b}/{r[0]}\n{r[3]}')
    elif cmd == 'h':
        for r in db.execute('select * from hadith where coll=? and num=?', pos[:2]):
            show_h(r, True)
    elif cmd == 'sn':
        for r in db.execute('select * from hadith where coll=? and (url=? or url glob ?)', (pos[0], f'https://sunnah.com/{pos[0]}:{pos[1]}', f'https://sunnah.com/{pos[0]}:{pos[1]}[a-z]')):
            show_h(r, True)
    elif cmd == 'q':
        m = re.fullmatch(r'(\d+):(\d+)(?:-(\d+))?', pos[0])
        if m:
            s, x, y = int(m[1]), int(m[2]), int(m[3] or m[2])
            rows = db.execute('select * from quran where s=? and a between ? and ?', (s, x, y)).fetchall()
        else:
            ws = [x.lower() for x in re.findall('[A-Za-z]+', pos[0]) if len(x) > 3]
            al = db.execute('select * from quran').fetchall()
            rows = sorted(al, key=lambda r: -sum(w in r[3].lower() for w in ws) + len(r[3]) / 5000)[:n]
        for r in rows:
            print(f'{r[0]}:{r[1]} {r[2]}\n   {r[3]}')
    elif cmd == 'books':
        for r in db.execute('select * from book order by id'):
            print(*r, sep=' | ')
    else:
        print(__doc__)


if __name__ == '__main__':
    db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    cur = []
    for x in sys.argv[1:] + ['+']:
        if x == '+':
            if cur:
                print('>>>', *cur); run(db, cur)
            cur = []
        else:
            cur.append(x)
    if len(sys.argv) == 1:
        print(__doc__)
