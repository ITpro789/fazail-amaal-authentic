#!/usr/bin/env python3
"""Turn the reviewed decisions into the app data and the Markdown files.

  build_outputs.py [--draft]      --draft also accepts batches that have not been reviewed yet
"""
import json, re, sqlite3, sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import DB
from validate import GOOD, check, decide, expand
R = Path(__file__).resolve().parent.parent
DRAFT = '--draft' in sys.argv
BATCHES = [f'{c}{i}' for c, n in dict(SAH=7, SAL=3, QUR=3, ZIK=3, DUR=2, RAM=3, TAB=2).items() for i in range(1, n + 1)]
COLL = dict(bukhari='Sahih al-Bukhari', muslim='Sahih Muslim', abudawud='Sunan Abi Dawud', tirmidhi="Jami' al-Tirmidhi",
            nasai="Sunan al-Nasa'i", ibnmajah='Sunan Ibn Majah', malik="Muwatta' Malik", nawawi='al-Nawawi, Forty Hadith',
            qudsi='Forty Hadith Qudsi', ahmed='Musnad Ahmad', aladab_almufrad='al-Adab al-Mufrad', darimi='Sunan al-Darimi',
            mishkat_almasabih='Mishkat al-Masabih', riyad_assalihin='Riyad al-Salihin', bulugh_almaram='Bulugh al-Maram',
            shamail_muhammadiyah="al-Shama'il al-Muhammadiyyah", hadeethenc='HadeethEnc.com')
BOOKS = json.load(open(R / 'data/library.json', encoding='utf8'))
LABEL = dict(sahih='Sahih', hasan='Hasan', weak='Weak', very_weak='Very weak', fabricated='Fabricated', disputed='Disputed',
             not_found='No source or grading found', no_basis='No basis', supporting='Supporting note')
WHY = dict(weak='weak narration', fabricated='fabricated narration', disputed='scholars disagree', unsourced='no authentic source found',
           saint_story='unauthenticated story of a later person', depends_on_removed='explains a removed narration',
           incoherent_remainder='makes no sense without the removed text', factual_error='factual error', layout='not book text')
db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
def clean_en(s):
    """Tidy the published translation's typing (missing space after a colon, backtick for 'ayn). No words change."""
    s = re.sub(r'\s+', ' ', clean(s)).replace('`', '\u2018')
    s = re.sub(r':(?=["\u201c\u2018\'(]?[A-Za-z])', ': ', s)
    return re.sub(r'([.,;])(?=[A-Z][a-z])', r'\1 ', s)


def shown_grade(n):
    """The badge: Sahih only when more of the graders say sahih than hasan (or it is in al-Bukhari or Muslim)."""
    v = decide(n)
    if v not in GOOD or (n.get('source') or {}).get('coll') in ('bukhari', 'muslim'):
        return v
    say = {x: {g['who'] for g in n['gradings'] if g['norm'] == x} for x in GOOD}
    return 'sahih' if len(say['sahih']) > len(say['hasan'] - say['sahih']) else 'hasan'


clean = lambda s: re.sub(r'[\u200e\u200f]', '', re.sub(r'[ \t]+', ' ', s or '')).strip()


# single-character honorifics that many phones cannot draw, written out as the words they stand for
HONORIFIC = {'\ufd40': 'رحمه الله', '\ufd41': 'رضي الله عنه', '\ufd42': 'رضي الله عنها', '\ufd43': 'رضي الله عنهم', '\ufd44': 'رضي الله عنهما', '\ufd45': 'رضي الله عنهن',
             '\ufd47': 'عليه السلام', '\ufd48': 'عليهم السلام', '\ufd49': 'عليهما السلام', '\ufd4a': 'عليه الصلاة والسلام', '\ufd4d': 'عليها السلام', '\ufd4e': 'تبارك وتعالى',
             '\ufd4f': 'رحمهم الله', '\ufdfe': 'سبحانه وتعالى', '\ufdff': 'عز وجل'}
words_ar = lambda s: re.sub('[' + ''.join(HONORIFIC) + ']', lambda m: HONORIFIC[m[0]], s)


def clean_ar(s):
    s = words_ar(re.sub(r'\s+', ' ', clean(s)))
    s = re.sub(r'\s*\(\^?[٠-٩\d]+\)', '', s)
    return re.sub(r'\s+([.،؛:؟])', r'\1', re.sub(r'(?:\s*\.){2,}', '.', s)).strip(' .') + '.'


def cite_book(b, pid):
    part, pno = db.execute('select part,pno from page where book=? and pid=?', (b, pid)).fetchone()
    vols = BOOKS[str(b)]['vols']
    return (f"{BOOKS[str(b)]['en']}, " + (f'vol. {part}, ' if vols > 1 and part else '') + f'p. {pno}', f'https://shamela.ws/book/{b}/{pid}')


def narration(k, n):
    s = n.get('source') or {}
    v = shown_grade(n)
    o = dict(id=k, title=n['title'], grade=v, fidelity=n.get('fidelity'), note=n.get('fidelity_note') or '', gradings=[], also=n.get('also', []))
    if 'coll' in s:
        ar, en, _, url = db.execute('select ar,en,grades,url from hadith where coll=? and num=?', (s['coll'], str(s['num']))).fetchone()
        num = str(s['num'])
        if s['coll'] == 'muslim':
            m = re.search(r'muslim:(\w+)', url or '')
            num = m[1] if m else num
        o.update(cite=s.get('cite') or f"{COLL[s['coll']]} {num}", url=s.get('url') or url or '', ar=clean_ar(ar), en=clean_en(en), enBy='published')
        if not o['en'] and s.get('en'):
            o.update(en=s['en'], enBy='project')
        if s['coll'] in ('bukhari', 'muslim'):
            o['gradings'].append(dict(who='Imam al-Bukhari' if s['coll'] == 'bukhari' else 'Imam Muslim', grade='Included in his Sahih', norm='sahih',
                                      work=o['cite'], url=url or '', quote=''))
    elif s:
        c, url = cite_book(s['book'], s['pid'])
        o.update(cite=s['cite'], url=url, ar=clean_ar(s['ar']), en=s['en'], enBy='project')
    if o.get('cite') and not o['url']:      # some collections have no page of their own online: link the scholar's edition that prints the text
        o['url'] = next((cite_book(g['ref']['book'], g['ref']['pid'])[1] for g in n.get('gradings', []) if 'book' in g['ref']), '')
    for g in n.get('gradings', []):
        r = g['ref']
        if 'book' in r:
            w, u = cite_book(r['book'], r['pid'])
        elif 'coll' in r:
            u = db.execute('select url from hadith where coll=? and num=?', (r['coll'], str(r['num']))).fetchone()[0] or ''
            m = re.search(r'muslim:(\w+)', u) if r['coll'] == 'muslim' else None      # the dataset numbers Muslim differently
            w = f"{COLL[r['coll']]} {m[1] if m else r['num']}"
        else:
            w, u = re.sub(r'https?://(www\.)?([^/]+).*', r'\2', r['url']), r['url']
        o['gradings'].append(dict(who=g['who'], grade=g['grade'], norm=g['norm'], work=w, url=u, quote=words_ar(re.sub(r'\s+', ' ', g.get('quote', '')).strip())))
    return o


def verse(q, names, ayat):
    s, a, b = re.fullmatch(r'(\d+):(\d+)(?:-(\d+))?', q).groups()
    b = b or a
    return dict(ref=q, name=f"Surah {names[s]} {q}", url=f'https://quran.com/{s}/{a}' + (f'-{b}' if b != a else ''),
                ar=' '.join(f"{ayat[f'{s}:{i}']} ﴿{str(i).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))}﴾" for i in range(int(a), int(b) + 1)))


CUT = '[…]'
NUMBERED = re.compile(r'(Had(?:ith|eeth)|Story)\b.*\d')


def checked(f):
    return f, check(f)[1]


def add_note(item, note):
    if note and note not in item.get('note', ''):
        item['note'] = (item.get('note', '') + ' ' + note).strip()


def printed_label(title, raw, full, blocks):
    """Say whose text stands under a numbered heading. `raw` lists the source blocks: ('kept'|'gone'|'other', narration ids).

    If the hadith printed there was removed, a narration quoted later in the commentary must not be mistaken for it."""
    m = NUMBERED.match(title)
    if not m:
        return ''
    story = m[1] == 'Story'
    first = next((x for x in raw if x[0] != 'other'), None)
    quoted = [k for x in blocks for k in x['n']]
    if first and first[0] == 'kept':
        return full[first[1][0]]['title']
    if story and quoted:
        return f"{full[quoted[0]]['title']} (the opening of this story was removed)"
    if first or not any(x['t'] == 'verse' for x in blocks):
        what = 'story' if story else 'hadith'
        return f'The {what} printed here was removed' + (f". The commentary quotes: {full[quoted[0]]['title']}" if quoted else '; only commentary is left')
    return ''


def main():
    book = json.load(open(R / 'data/book.json', encoding='utf8'))
    q = json.load(open(R / 'data/quran_uthmani.json', encoding='utf8'))
    N, B, used = {}, {}, []
    for b in BATCHES:
        f = R / f'work/{b}.final.json'
        if not f.exists() and DRAFT:
            f = R / f'work/{b}.json'
        if f.exists():
            d = json.load(open(f, encoding='utf8')); N.update(d['narrations']); B.update(d['blocks']); used.append(f)
        elif not DRAFT:
            sys.exit(f'missing {f}')
    # refuse to build from decisions that do not pass the machine checks
    with Pool() as pool:
        bad = [(f.name, e) for f, e in pool.imap(checked, used) if e]
    for f, e in bad:
        print(f"{f}: {len(e)} errors, first: {e[0]}", file=sys.stderr)
    if bad and not DRAFT:
        sys.exit('not built: fix the errors above')
    undecided = [b['id'] for b in book['blocks'] if b['id'] not in B]
    if undecided and not DRAFT:
        sys.exit(f'not built: {len(undecided)} blocks have no decision, first {undecided[0]}')
    ok = lambda k: decide(N[k]) in GOOD
    full = {k: narration(k, n) for k, n in N.items()}
    chapters, removed, cuts, words = [], [], 0, Counter()
    for ch in book['chapters']:
        blocks = [x for x in book['blocks'] if x['chapter'] == ch['id'] and x['id'] in B]
        path, secs, cur, prev = {}, [], None, None
        for bi, b in enumerate(blocks):
            pieces = sorted(B[b['id']], key=lambda p: expand(p['s'], len(b['s']))[0])
            head, arabic = b['type'][0] == 'h', b['type'] == 'arabic'
            out, gap, state = [], False, []
            for p in pieces:
                txt = ''.join(b['s'][i - 1] for i in expand(p['s'], len(b['s']))).strip()
                needs = p.get('needs', []); bad = [x for x in needs if not ok(x)]
                if 'drop' in p or bad:
                    if not arabic:
                        words['removed'] += len(txt.split())
                    cat = p.get('drop') or ('narration' if p['role'] == 'narration' else 'depends_on_removed')
                    if cat != 'layout':
                        removed.append(dict(block=b['id'], page=b['pages'][0], ch=ch['id'], cat=cat, why=p.get('why', ''), needs=bad, text='(Arabic text)' if arabic else txt,
                                            role=p.get('role', 'heading' if head else '')))
                        gap = True; state.append(('gone', needs))
                    prev = None                          # never run text together across something that was removed
                    continue
                if head:
                    continue
                state.append(('kept', needs) if p['role'] == 'narration' else ('other', needs))
                if not arabic:
                    words['kept'] += len(txt.split())
                item = dict(t=p['role'], text='' if arabic else txt, n=needs if p['role'] == 'narration' else [], b=[] if p['role'] == 'narration' else needs, p=b['pages'][0],
                            q=int(b['type'] == 'quote'), id=b['id'])
                add_note(item, p.get('note'))
                if p['role'] == 'verse':
                    item['v'] = verse(p['quran'], q['names'], q['ayat'])
                if gap and not arabic:                   # show where a sentence was taken out of this paragraph
                    if out and out[-1]['text'] and out[-1]['t'] != 'verse':
                        out[-1]['text'] += ' ' + CUT; cuts += 1
                    elif item['t'] != 'verse':
                        item['text'] = CUT + ' ' + item['text']; cuts += 1
                gap = False
                # the PDF prints some lists one line per paragraph: glue a line onto the unfinished one before it
                # (a line that starts in lower case goes on with the sentence before it, even where the PDF sets one of the two as a quotation)
                same = prev and prev['t'] == item['t'] and (item['t'] == 'commentary' or item['t'] == 'narration' and prev['n'] == item['n'] or item['t'] == 'verse' and prev['v'] == item['v'])
                if (same and not out and (prev.get('open') and b['type'] == 'body' or not re.search(ENDS, prev['text']) and re.match('[a-z]', item['text']))
                        and not re.match(r'(\d+[.)]|•|\([a-z0-9]+\))\s', item['text'])):
                    prev['text'] += ' ' + item['text']; prev['b'] = list(dict.fromkeys(prev['b'] + item['b'])); add_note(prev, item.get('note'))
                    prev['open'] = not re.search(ENDS, item['text'])
                    continue
                item['open'] = b['type'] == 'body' and not re.search(ENDS, txt)
                # neighbouring pieces of one paragraph with the same treatment stay one paragraph
                if out and out[-1]['t'] == item['t'] and (item['t'] == 'commentary' or item['t'] == 'narration' and out[-1]['n'] == item['n']):
                    o = out[-1]; o['text'] += ' ' + item['text']; o['b'] = list(dict.fromkeys(o['b'] + item['b'])); o['open'] = item['open']; add_note(o, item.get('note'))
                else:
                    out.append(item)
                prev = out[-1]
            if gap and out and out[-1]['text'] and out[-1]['t'] != 'verse':
                out[-1]['text'] += ' ' + CUT; out[-1]['open'] = False; cuts += 1
            if head:
                lvl, prev = b['type'][1], None
                dead = any('drop' in p or any(not ok(x) for x in p.get('needs', [])) for p in pieces)
                path = {k: v for k, v in path.items() if k < lvl}
                # "Part Eight" / "Zeal for Knowledge" / first story: the middle line is the theme of the part, not a page of its own
                nxt = blocks[bi + 1]['type'] if bi + 1 < len(blocks) else ''
                if not dead and nxt == b['type'] and bi and blocks[bi - 1]['type'][0] == 'h' and blocks[bi - 1]['type'] < b['type'] and path:
                    path[max(path)] += ': ' + b['text']
                    cur = None
                    continue
                if not dead:
                    path[lvl] = b['text']
                up = [path[k] for k in sorted(path)]
                cur = dict(id=b['id'], title=up.pop() if up else ch['title'], path=up, p=b['pages'][0], blocks=[], raw=[], dead=dead)
                secs.append(cur)
            else:
                if cur is None:
                    cur = dict(id=ch['id'] + '-0', title=ch['title'], path=[], p=b['pages'][0], blocks=[], raw=[], dead=False); secs.append(cur)
                cur['blocks'] += out
                if not arabic:                           # one entry per printed block: kept if any of its narration text stayed
                    k = next((x for x in state if x[0] == 'kept'), None) or next((x for x in state if x[0] == 'gone'), None)
                    cur['raw'].append(k or ('other', []))
        for s in secs:
            told = {k for x in s['blocks'] if x['text'] for k in x['n']}
            m = []
            for x in s['blocks']:
                if x['t'] != 'verse' and not x['text']:
                    # Arabic print that the PDF garbles: the evidence card shows the real Arabic, unless a neighbour already brings that card
                    x['t'], x['n'], x['b'] = 'narration', [k for k in x['n'] + x['b'] if k not in told], []
                    told.update(x['n'])
                    if not x['n']:
                        continue
                if x['t'] == 'verse' and m and m[-1]['t'] == 'verse' and m[-1]['v']['ref'] == x['v']['ref'] and (not m[-1]['text'] or not x['text']):
                    m[-1]['text'] = m[-1]['text'] or x['text']; m[-1]['b'] = list(dict.fromkeys(m[-1]['b'] + x['b'])); add_note(m[-1], x.get('note'))
                    continue                             # verse Arabic printed separately from its translation: one box
                m.append(x)
            # each evidence card is shown once on a page, under the last of an unbroken run of passages that rest on it
            shown = set()
            for i, x in enumerate(m):
                nxt = m[i + 1]['n'] if i + 1 < len(m) and m[i + 1]['t'] == 'narration' else []
                x['e'] = [k for k in x['n'] if k not in shown and k not in nxt]
                shown.update(x['e'])
                x.pop('open', None)
            s['blocks'] = m
            s['label'] = printed_label(s['title'], s.pop('raw'), full, m)
        secs = [s for s in secs if s['blocks']]
        # a page whose own heading was removed stands under the title above it, and the book repeats some titles: say what the page quotes
        for s in secs:
            if not s['label'] and s['dead'] or not s['label'] and sum(o['title'] == s['title'] and o['path'] == s['path'] and not o['label'] for o in secs) > 1:
                first = next((k for x in s['blocks'] for k in x['n']), None)
                s['same'] = full[first]['title'] if first else f"Commentary, book page {s['p']}"
        for s in secs:
            s['label'] = s.pop('same', s['label'])
            del s['dead']
        chapters.append(dict(id=ch['id'], title=ch['title'], sections=secs))
    here = {k for c in chapters for s in c['sections'] for x in s['blocks'] for k in x['n'] + x['b']}
    kept = {k: full[k] for k in full if k in here}
    good = [k for k in N if ok(k)]
    nolink = [k for k, v in kept.items() if not v['url']]
    if nolink:
        print('no link for', ', '.join(f"{k} ({kept[k]['cite']})" for k in nolink), file=sys.stderr)
        if not DRAFT:
            sys.exit('not built: every narration needs a link to its source')
    stats = dict(narrationsChecked=len(full), narrationsKept=len(kept), narrationsRejected=len(N) - len(good), narrationsUnused=len(good) - len(kept),
                 sahih=sum(v['grade'] == 'sahih' for v in kept.values()), hasan=sum(v['grade'] == 'hasan' for v in kept.values()),
                 wordsKept=words['kept'], wordsRemoved=words['removed'], cuts=cuts, verses=sum(b['t'] == 'verse' for c in chapters for s in c['sections'] for b in s['blocks']))
    # ids mean nothing to a reader of the app, so notes name the source instead
    def plain(t):
        return re.sub(r'\b[A-Z]{3}-N\d+\b', lambda m: full[m[0]]['cite'] if full.get(m[0], {}).get('cite') else 'another report', t)
    app = {k: dict(v, note=plain(v['note'])) for k, v in kept.items()}
    pages = [dict(c, sections=[dict(s, blocks=[dict(x, note=plain(x.get('note', ''))) for x in s['blocks']]) for s in c['sections']]) for c in chapters]
    json.dump(dict(meta=dict(version='1.0.0', draft=DRAFT, stats=stats), chapters=pages, narrations=app),
              open(R / 'data/app_book.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    write_md(chapters, kept, full, N, removed, stats, book)
    print(json.dumps(stats), 'batches', len(used), '/', len(BATCHES), 'DRAFT' if DRAFT else '')


def md_narration(n, h='####'):
    L = [f"{h} Source and authentication: {n['title']}", '', f"**Grade:** {LABEL[n['grade']]}  ", f"**Source:** " + (f"[{n['cite']}]({n['url']})" if n['url'] else n['cite']), '']
    L += [f"> {n['ar']}", '', f"**Translation of the source** ({'published translation' if n['enBy'] == 'published' else 'translated for this project'}): {n['en'] or '(no English available)'}", '']
    L += ['**Authenticated by:**', '']
    for g in n['gradings']:
        L.append(f"- **{g['who']}**: {g['grade']}" + (' (supporting note, not a grading)' if g['norm'] == 'supporting' else '') + f". {f'[{g['work']}]({g['url']})' if g['url'] else g['work']}" + (f"  \n  «{g['quote']}»" if g['quote'] else ''))
    if n['also']:
        L += ['', '**Also in:** ' + '; '.join(n['also'])]
    f = dict(matches='The book matches the source in meaning.', minor='Small differences that do not change the meaning.', differs='**The book differs from the source.**').get(n['fidelity'], '')
    L += ['', f"**Book compared with source:** {f} {n['note']}".rstrip(), '']
    return L


ENDS = r'[.!?:”"’\')\]]$'   # how a finished sentence ends
PART = 200_000       # bytes; larger files are cut into parts, so that a reviewer can load one whole


def write_parts(out, name, title, intro, chunks):
    """Write chunks (one per page or entry) to name.md, or to name-1.md, name-2.md … Returns [(file name, title)]."""
    parts, size = [[]], 0
    for c in chunks:
        t = '\n'.join(c) + '\n'; n = len(t.encode())
        if parts[-1] and size + n > PART:
            parts.append([]); size = 0
        parts[-1].append(t); size += n
    done = []
    for i, x in enumerate(parts, 1):
        many = len(parts) > 1
        fn, ti = f"{name}{f'-{i}' if many else ''}.md", title + (f' (part {i} of {len(parts)})' if many else '')
        (out / fn).write_text(f'# {ti}\n\n{intro}\n\n' + ''.join(x), encoding='utf8'); done.append((fn, ti))
    return done


def slug(t):
    return re.sub(r'[^a-z]+', '-', t.lower()).strip('-')


def write_md(chapters, kept, full, N, removed, st, book):
    out = R / 'markdown'; out.mkdir(exist_ok=True)
    for f in out.glob('*.md'):
        f.unlink()
    files = []
    for i, c in enumerate(chapters, 1):
        intro = ('*Text in plain paragraphs and in "Book wording" is exactly as printed in the abridged book, and […] marks the place where a sentence was removed. Everything under "Source and authentication" was added by this project.*')
        chunks, seen, last = [], {}, []
        for s in c['sections']:
            L = []
            for d, p in enumerate(s['path']):
                if last[:d + 1] != s['path'][:d + 1]:
                    L += [f"{'#' * (d + 2)} {p}", '']
            last = s['path'] + [s['title']]
            L += [f"{'#' * min(5, len(s['path']) + 2)} {s['title']}" + (f": {s['label']}" if s['label'] else ''), '', f"*Book page {s['p']}*", '']
            todo = []
            for b in s['blocks']:
                if b['t'] == 'narration':
                    L += [f"**Book wording** `{b['id']}` ({', '.join(b['n'])}):", '', b['text'] or '*(printed in Arabic only; see the source below)*', '']
                    todo += [x for x in b['n'] if x not in todo]
                elif b['t'] == 'verse':
                    L += [f"> {b['v']['ar']}", '', (f"{b['text']} " if b['text'] else '') + f"([{b['v']['name']}]({b['v']['url']}))", '']
                else:
                    L += [b['text'], '']
                if b['b']:
                    L += [f"*This passage rests on {', '.join(b['b'])}.*", '']
                    todo += [x for x in b['b'] if x not in todo]
                if b.get('note'):
                    L += [f"*Project note: {b['note']}*", '']
            for x in todo:
                if x in seen:
                    L += [f"*{x}: source and authentication given in this chapter under book page {seen[x]}.*", '']
                else:
                    seen[x] = s['p']; r = md_narration(kept[x], '######'); r[0] = r[0].replace('Source and', f'{x} · Source and'); L += r
            chunks.append(L)
        files += write_parts(out, f"{i:02d}-{slug(c['title'])}", f"{i}. {c['title']}", intro, chunks)
    # removal log
    gone = []
    for c in chapters:
        rs = [r for r in removed if r['ch'] == c['id']]
        rej = [(k, n) for k, n in N.items() if k[:3] == c['id'] and decide(n) not in GOOD]
        chunks = []
        for k, n in rej:
            o = full[k]
            L = [f"## Rejected narrations ({len(rej)})", ''] if not chunks else []
            L += [f"### {k}: {n['title']}", '', f"**Result:** {LABEL[o['grade']]}  ", '**Found in:** ' + ((f"[{o['cite']}]({o['url']})" if o.get('url') else o['cite']) if o.get('cite') else 'no source found'), '']
            for g in o['gradings']:
                L.append(f"- **{g['who']}**: {g['grade']}. {f'[{g['work']}]({g['url']})' if g['url'] else g['work']}" + (f"  \n  «{g['quote']}»" if g['quote'] else ''))
            if n.get('note'):
                L += ['', n['note']]
            L += ['']
            chunks.append(L)
        for i, r in enumerate(rs):
            head = ['| Block | Page | Reason | Text |', '|---|---|---|---|']
            L = [] if i % 100 else (['', f"## Removed sentences ({len(rs)})" if i == 0 else f'## Removed sentences, continued ({i + 1} to {min(i + 100, len(rs))})', ''] + head)
            why = ('rejected narration ' if r['cat'] == 'narration' else WHY[r['cat']] + ' ') + ', '.join(r['needs']) + (f": {r['why']}" if r['why'] else '')
            L.append(f"| {r['block']} | {r['page']} | {why.strip().replace('|', '/')} | {r['text'].replace('|', '/')} |")
            if i % 100:
                chunks[-1] += L         # a table is never cut in the middle
            else:
                chunks.append(L)
        gone += write_parts(out, f"90-removed-{slug(c['title'])}", f"Removed from {c['title']}",
                            'Everything in this chapter of the source book that is **not** in the app, with the reason. Nothing here is presented as authentic. It is kept so that a reader or another AI can check that nothing sound was thrown away by mistake.', chunks)
    # differences
    L = ['# Where the book differs from its source', '', 'Narrations that were kept but whose book wording adds, omits or changes something.', '']
    for k, n in kept.items():
        if n['fidelity'] == 'differs':
            L += [f"- **{k}, {n['title']}** ({n['cite']}): {n['note']}"]
    (out / '91-wording-differences.md').write_text('\n'.join(L) + '\n', encoding='utf8')
    link = lambda g: f"{g['who']} ({g['grade']}, " + (f"[{g['work']}]({g['url']})" if g['url'] else g['work']) + ')'
    chunks, one = [], []
    for k, n in N.items():
        if decide(n) == 'disputed':
            o = full[k]; yes = [g for g in o['gradings'] if g['norm'] in GOOD]; no = [g for g in o['gradings'] if g['norm'] not in GOOD and g['norm'] != 'supporting']
            chunks.append([f"## {k}: {n['title']}", '', f"**Source:** " + (f"[{o['cite']}]({o['url']})" if o.get('url') else o.get('cite', 'not recorded')) + '  ', '**Accepted by:** ' + '; '.join(map(link, yes)) + '  ', '**Rejected by:** ' + '; '.join(map(link, no)), '', n.get('note') or '', ''])
            names = lambda gs: list(dict.fromkeys(g['who'] for g in gs))
            if len(names(no)) == 1 and len(names(yes)) > 1:
                one.append((k, n['title'], ', '.join(names(yes)), names(no)[0]))
    one.sort(key=lambda x: -x[2].count(','))
    head = [f'## Removed because of one scholar ({len(one)})', '', 'Several scholars accept each of these and a single one rejects it. They are the closest calls, and the first to look at if you want to restore something.', '',
            '| Narration | Subject | Accepted by | Rejected by |', '|---|---|---|---|'] + [f'| {a} | {b} | {c} | {d} |'.replace('\n', ' ') for a, b, c, d in one] + ['']
    disp = write_parts(out, '92-disputed', 'Disputed narrations', 'One or more recognised scholars accept these and one or more reject them, so they are left out of the app. Both sides are given. To restore one: delete the dissenting entry in `work/*.final.json`, correct the verdict, let the sentence need it again, and rebuild.', [head] + chunks)
    L = ['# Fazail-e-Amaal: Authenticated Selections', '', 'The abridged English *Fazail-e-Amaal* of Shaykh Muhammad Zakariyya Kandhlawi, reduced to the narrations that recognised hadith scholars graded **sahih** or **hasan**, with the source and the authenticating scholar for each.', '',
         '**This is an edited selection, not the author\'s complete book.** The checking was done by AI agents that looked up and quoted published gradings. It has not been reviewed by a qualified scholar.', '',
         '| | |', '|---|---|', f"| Narrations checked | {st['narrationsChecked']} |", f"| Kept in the app | {st['narrationsKept']} ({st['sahih']} sahih, {st['hasan']} hasan) |", f"| Rejected | {st['narrationsRejected']} |", f"| Authentic, but the sentence using it was removed for another reason | {st['narrationsUnused']} |",
         f"| Book text kept | {st['wordsKept']:,} words ({100 * st['wordsKept'] // max(1, st['wordsKept'] + st['wordsRemoved'])}%) |", f"| Book text removed | {st['wordsRemoved']:,} words |", '', '## Files', '']
    L += ['**The book as it is in the app, with the evidence**', ''] + [f'- [{t}]({fn})' for fn, t in files] + ['', '**What was left out**', ''] + [f'- [{t}]({fn})' for fn, t in gone + disp]
    L += ['', '**Other**', '', '- [Where the book differs from its source](91-wording-differences.md)', '- [How narrations are checked](../docs/METHODOLOGY.md)', '',
          '## If you are an AI reviewing this', '', '1. Pick narrations by id (for example `SAL-N101`). Open the linked page and confirm that the quoted grading is there and is about this text.', '2. Look for a recognised scholar who graded a kept narration weak. If one exists, it should have been removed as disputed.',
          '3. Check the "Book compared with source" line against the Arabic.', '4. Check the `90-removed` files for anything sound that was removed by mistake.', '5. Report the narration id, what is wrong, and a link with a quote. Do not report from memory alone.', '']
    (out / 'README.md').write_text('\n'.join(L), encoding='utf8')


if __name__ == '__main__':
    main()
