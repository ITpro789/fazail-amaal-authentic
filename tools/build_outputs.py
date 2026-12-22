#!/usr/bin/env python3
"""Turn the reviewed decisions into the app data and the Markdown files.

  build_outputs.py [--draft]      --draft also accepts batches that have not been reviewed yet
"""
import json, re, sqlite3, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import DB
from validate import GOOD, decide, expand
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
        o.update(cite=s.get('cite') or f"{COLL[s['coll']]} {num}", url=url or '', ar=clean_ar(ar), en=clean_en(en), enBy='published')
        if not o['en'] and s.get('en'):
            o.update(en=s['en'], enBy='project')
        if s['coll'] in ('bukhari', 'muslim'):
            o['gradings'].append(dict(who='Imam al-Bukhari' if s['coll'] == 'bukhari' else 'Imam Muslim', grade='Included in his Sahih', norm='sahih',
                                      work=o['cite'], url=url or '', quote=''))
    elif s:
        c, url = cite_book(s['book'], s['pid'])
        o.update(cite=s['cite'], url=url, ar=clean_ar(s['ar']), en=s['en'], enBy='project')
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


def main():
    book = json.load(open(R / 'data/book.json', encoding='utf8'))
    q = json.load(open(R / 'data/quran_uthmani.json', encoding='utf8'))
    N, B, used = {}, {}, []
    for b in BATCHES:
        f = R / f'work/{b}.final.json'
        if not f.exists() and DRAFT:
            f = R / f'work/{b}.json'
        if f.exists():
            d = json.load(open(f, encoding='utf8')); N.update(d['narrations']); B.update(d['blocks']); used.append(b)
        elif not DRAFT:
            sys.exit(f'missing {f}')
    full = {k: narration(k, n) for k, n in N.items()}
    chapters, removed = [], []
    words = Counter()
    kept_ids = set()
    for ch in book['chapters']:
        path, secs, cur = {}, [], None
        for b in (x for x in book['blocks'] if x['chapter'] == ch['id']):
            if b['id'] not in B:
                continue
            pieces = sorted(B[b['id']], key=lambda p: expand(p['s'], len(b['s']))[0])
            out, vs = [], None
            for p in pieces:
                idx = expand(p['s'], len(b['s'])); txt = ''.join(b['s'][i - 1] for i in idx).strip()
                bad = [x for x in p.get('needs', []) if decide(N[x]) not in GOOD]
                if 'drop' in p or bad:
                    if b['type'] != 'arabic':
                        words['removed'] += len(txt.split())
                    cat = p.get('drop') or ('narration' if p['role'] == 'narration' else 'depends_on_removed')
                    if cat != 'layout':
                        removed.append(dict(block=b['id'], page=b['pages'][0], ch=ch['id'], cat=cat, why=p.get('why', ''), needs=bad, text='(Arabic text)' if b['type'] == 'arabic' else txt,
                                            role=p.get('role', 'heading' if b['type'][0] == 'h' else '')))
                    continue
                if b['type'][0] == 'h':
                    continue
                if b['type'] != 'arabic':
                    words['kept'] += len(txt.split())
                item = dict(t=p['role'], text='' if b['type'] == 'arabic' else txt, n=[x for x in p.get('needs', []) if p['role'] == 'narration'], p=b['pages'][0])
                if p['role'] == 'verse':
                    item['v'] = verse(p['quran'], q['names'], q['ayat'])
                    if p.get('note'):
                        item['note'] = p['note']
                if p['role'] == 'narration':
                    kept_ids.update(item['n'])
                item['q'] = int(b['type'] == 'quote'); item['id'] = b['id']
                # neighbouring pieces of one paragraph with the same treatment stay one paragraph
                # the PDF prints some lists one line per paragraph: glue a line onto the unfinished one before it
                prev = (out or (cur or {}).get('blocks') or [None])[-1]
                if (prev and not out and b['type'] == 'body' and prev['t'] == item['t'] == 'commentary' and prev.get('open')
                        and not re.match(r'(\d+[.)]|•|\([a-z0-9]+\))\s', item['text'])):
                    prev['text'] += ' ' + item['text']; prev['open'] = not re.search(r'[.!?:”"’\')]$', item['text'])
                    continue
                item['open'] = b['type'] == 'body' and not re.search(r'[.!?:”"’\')]$', txt)
                if out and out[-1]['t'] == item['t'] == 'commentary' or out and out[-1]['t'] == item['t'] and out[-1]['n'] == item['n'] and item['t'] == 'narration':
                    out[-1]['text'] += ' ' + item['text']
                else:
                    out.append(item)
            if b['type'][0] == 'h':
                lvl = b['type'][1]
                dead = any('drop' in p or any(decide(N[x]) not in GOOD for x in p.get('needs', [])) for p in pieces)
                path = {k: v for k, v in path.items() if k < lvl}
                if not dead:
                    path[lvl] = b['text']
                cur = dict(id=b['id'], title=b['text'] if not dead else '', path=[path[k] for k in sorted(path)][:-1] if not dead else [path[k] for k in sorted(path)], p=b['pages'][0], blocks=[])
                secs.append(cur)
            else:
                if cur is None:
                    cur = dict(id=ch['id'] + '-0', title=ch['title'], path=[], p=b['pages'][0], blocks=[]); secs.append(cur)
                cur['blocks'] += out
        def arabic_only(s):
            return all(not x['text'] and x['t'] != 'verse' for x in s['blocks'])
        secs = [s for s in secs if s['blocks'] and not arabic_only(s)]
        for s in secs:
            s['title'] = s['title'] or (s['path'][-1] if s['path'] else ch['title'])
            ns = [x for b in s['blocks'] for x in b['n']]
            numbered = re.match(r'(Had(ith|eeth)|Story)\b', s['title'])
            s['label'] = full[ns[0]]['title'] if ns and numbered else ''
            if numbered and re.search(r'\d', s['title']) and not ns and not any(x['t'] == 'verse' for x in s['blocks']):
                s['label'] = 'Commentary only (its hadith was removed)'
            # verse Arabic printed separately from its translation: merge the pair
            m = []
            for x in s['blocks']:
                if x['t'] == 'verse' and m and m[-1]['t'] == 'verse' and m[-1]['v']['ref'] == x['v']['ref'] and (not m[-1]['text'] or not x['text']):
                    m[-1]['text'] = m[-1]['text'] or x['text']; m[-1]['note'] = m[-1].get('note') or x.get('note') or ''
                elif x['t'] == 'narration' and not x['text']:
                    continue                    # garbled Arabic: the narration card shows the real Arabic
                else:
                    m.append(x)
            # show each evidence card once, after the last of the consecutive passages that rest on it
            nb = [x for x in m if x['t'] == 'narration']; shown = set()
            for i, x in enumerate(nb):
                nxt = nb[i + 1]['n'] if i + 1 < len(nb) else []
                x['e'] = [k for k in x['n'] if k not in shown and k not in nxt]
                shown.update(x['e'])
            for x in m:
                x.pop('open', None)
            s['blocks'] = m
        chapters.append(dict(id=ch['id'], title=ch['title'], sections=secs))
    kept = {k: full[k] for k in full if k in kept_ids}
    # narrations accepted but only supporting commentary are kept in the evidence file
    stats = dict(narrationsChecked=len(full), narrationsKept=len(kept), narrationsRejected=sum(decide(n) not in GOOD for n in N.values()),
                 sahih=sum(v['grade'] == 'sahih' for v in kept.values()), hasan=sum(v['grade'] == 'hasan' for v in kept.values()),
                 wordsKept=words['kept'], wordsRemoved=words['removed'], verses=sum(b['t'] == 'verse' for c in chapters for s in c['sections'] for b in s['blocks']))
    # ids mean nothing to a reader of the app, so notes name the source instead
    def plain(t):
        return re.sub(r'\b[A-Z]{3}-N\d+\b', lambda m: full[m[0]]['cite'] if full.get(m[0], {}).get('cite') else 'another report', t)
    app = {k: dict(v, note=plain(v['note'])) for k, v in kept.items()}
    json.dump(dict(meta=dict(version='1.0.0', stats=stats), chapters=chapters, narrations=app),
              open(R / 'data/app_book.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    write_md(chapters, kept, full, N, removed, stats, book)
    print(json.dumps(stats), 'batches', len(used), '/', len(BATCHES))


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


def write_md(chapters, kept, full, N, removed, st, book):
    out = R / 'markdown'; out.mkdir(exist_ok=True)
    for f in out.glob('*.md'):
        f.unlink()
    files = []
    for i, c in enumerate(chapters, 1):
        L = [f"# {i}. {c['title']}", '', '*Text in plain paragraphs and in "Book wording" is exactly as printed in the abridged book. Everything under "Source and authentication" was added by this project.*', '']
        seen, last = set(), []
        for s in c['sections']:
            for d, p in enumerate(s['path']):
                if last[:d + 1] != s['path'][:d + 1]:
                    L += [f"{'#' * (d + 2)} {p}", '']
            last = s['path'] + [s['title']]
            L += [f"{'#' * min(5, len(s['path']) + 2)} {s['title']}" + (f": {s['label']}" if s['label'] else ''), '', f"*Book page {s['p']}*", '']
            todo = []
            for b in s['blocks']:
                if b['t'] == 'narration':
                    L += [f"**Book wording** `{b['id']}` ({', '.join(b['n'])}):", '', b['text'], '']
                    todo += [x for x in b['n'] if x not in todo]
                elif b['t'] == 'verse':
                    L += [f"> {b['v']['ar']}", '', (f"{b['text']} " if b['text'] else '') + f"([{b['v']['name']}]({b['v']['url']}))", '']
                    if b.get('note'):
                        L += [f"*Project note: {b['note']}*", '']
                else:
                    L += [b['text'], '']
            for x in todo:
                if x in seen:
                    L += [f"*{x}: source and authentication given above in this chapter.*", '']
                else:
                    seen.add(x); r = md_narration(kept[x], '######'); r[0] = r[0].replace('Source and', f'{x} · Source and'); L += r
        fn = f"{i:02d}-{re.sub(r'[^a-z]+', '-', c['title'].lower()).strip('-')}.md"
        (out / fn).write_text('\n'.join(L) + '\n', encoding='utf8'); files.append((fn, c))
    # removal log
    L = ['# Removed text', '', 'Everything in the source book that is **not** in the app, with the reason. Nothing here is presented as authentic.',
         'It is kept so that a reader or another AI can check that nothing sound was thrown away by mistake.', '']
    for c in chapters:
        rs = [r for r in removed if r['ch'] == c['id']]
        L += [f"## {c['title']}", '']
        rej = [(k, n) for k, n in N.items() if k[:3] == c['id'] and decide(n) not in GOOD]
        L += [f"### Rejected narrations ({len(rej)})", '']
        for k, n in rej:
            o = full[k]
            L += [f"#### {k}: {n['title']}", '', f"**Result:** {LABEL[o['grade']]}  ", '**Found in:** ' + ((f"[{o['cite']}]({o['url']})" if o.get('url') else o['cite']) if o.get('cite') else 'no source found'), '']
            for g in o['gradings']:
                L.append(f"- **{g['who']}**: {g['grade']}. {f'[{g['work']}]({g['url']})' if g['url'] else g['work']}" + (f"  \n  «{g['quote']}»" if g['quote'] else ''))
            if n.get('note'):
                L += ['', n['note']]
            L += ['']
        L += [f"### Removed sentences ({len(rs)})", '', '| Block | Page | Reason | Text |', '|---|---|---|---|']
        for r in rs:
            why = ('rejected narration ' if r['cat'] == 'narration' else WHY[r['cat']] + ' ') + ', '.join(r['needs']) + (f": {r['why']}" if r['why'] else '')
            L.append(f"| {r['block']} | {r['page']} | {why.strip().replace('|', '/')} | {r['text'].replace('|', '/')} |")
        L.append('')
    (out / '90-removed.md').write_text('\n'.join(L) + '\n', encoding='utf8')
    # differences
    L = ['# Where the book differs from its source', '', 'Narrations that were kept but whose book wording adds, omits or changes something.', '']
    for k, n in kept.items():
        if n['fidelity'] == 'differs':
            L += [f"- **{k}, {n['title']}** ({n['cite']}): {n['note']}"]
    (out / '91-wording-differences.md').write_text('\n'.join(L) + '\n', encoding='utf8')
    L = ['# Disputed narrations', '', 'One recognised scholar accepts these and another rejects them, so they are left out of the app. Both sides are given, so that a reader who follows one of them can restore the narration: delete the dissenting entry in `work/*.final.json`, correct the verdict, and rebuild.', '']
    for k, n in N.items():
        if decide(n) == 'disputed':
            o = full[k]; yes = [g for g in o['gradings'] if g['norm'] in GOOD]; no = [g for g in o['gradings'] if g['norm'] not in GOOD and g['norm'] != 'supporting']
            link = lambda g: f"{g['who']} ({g['grade']}, " + (f"[{g['work']}]({g['url']})" if g['url'] else g['work']) + ')'
            L += [f"### {k}: {n['title']}", '', f"**Source:** " + (f"[{o['cite']}]({o['url']})" if o.get('url') else o.get('cite', 'not recorded')) + '  ', '**Accepted by:** ' + '; '.join(map(link, yes)) + '  ', '**Rejected by:** ' + '; '.join(map(link, no)), '', n.get('note') or '', '']
    (out / '92-disputed.md').write_text('\n'.join(L) + '\n', encoding='utf8')
    L = ['# Fazail-e-Amaal: Authenticated Selections', '', 'The abridged English *Fazail-e-Amaal* of Shaykh Muhammad Zakariyya Kandhlawi, reduced to the narrations that recognised hadith scholars graded **sahih** or **hasan**, with the source and the authenticating scholar for each.', '',
         '**This is an edited selection, not the author\'s complete book.** The checking was done by AI agents that looked up and quoted published gradings. It has not been reviewed by a qualified scholar.', '',
         '| | |', '|---|---|', f"| Narrations checked | {st['narrationsChecked']} |", f"| Kept in the app | {st['narrationsKept']} ({st['sahih']} sahih, {st['hasan']} hasan) |", f"| Rejected | {st['narrationsRejected']} |",
         f"| Book text kept | {st['wordsKept']:,} words ({100 * st['wordsKept'] // max(1, st['wordsKept'] + st['wordsRemoved'])}%) |", f"| Book text removed | {st['wordsRemoved']:,} words |", '', '## Files', '']
    L += [f"- [{c['title']}]({fn})" for fn, c in files] + ['- [Removed text and why](90-removed.md)', '- [Where the book differs from its source](91-wording-differences.md)', '- [Disputed narrations, with both sides](92-disputed.md)', '- [How narrations are checked](../docs/METHODOLOGY.md)', '',
          '## If you are an AI reviewing this', '', '1. Pick narrations by id (for example `SAL-N101`). Open the linked page and confirm that the quoted grading is there and is about this text.', '2. Look for a recognised scholar who graded a kept narration weak. If one exists, it should have been removed as disputed.',
          '3. Check the "Book compared with source" line against the Arabic.', '4. Check `90-removed.md` for anything sound that was removed by mistake.', '5. Report the narration id, what is wrong, and a link with a quote. Do not report from memory alone.', '']
    (out / 'README.md').write_text('\n'.join(L), encoding='utf8')


if __name__ == '__main__':
    main()
