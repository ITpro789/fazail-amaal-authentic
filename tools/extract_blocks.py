#!/usr/bin/env python3
"""Turn the character dump of the source PDF into ID'd, verbatim text blocks.

Usage: extract_blocks.py <source.pdf> <out.json>

No wording is ever changed here. The only transformations are:
  * line wraps are joined back into paragraphs
  * running page headers, footers and tables of contents are dropped
  * the decorative honorific glyphs are written out as Unicode Arabic
"""
import json, re, sys
from multiprocessing import Pool
import pdfplumber

AGA = {'(cid:2)': 'عليه السلام', '(cid:3)': 'رضي الله عنهم', '(cid:4)': 'ﷺ',
       '(cid:5)': 'سبحانه وتعالى', '(cid:6)': 'رضي الله عنه', '(cid:1)': ''}
CHAPTERS = [('SAH', 'Stories of the Sahaabah', 6), ('SAL', 'Virtues of Salaah', 128),
            ('QUR', 'Virtues of the Glorious Qur-aan', 190), ('ZIK', 'Virtues of Zikr', 234),
            ('DUR', 'Virtues of Durood and Salaam', 290), ('RAM', 'Virtues of Ramadhaan', 328),
            ('TAB', 'Virtues of Tabligh', 380)]
ARABIC_FONTS = ('noorehidayat', 'Tajweed', 'NafeesNastaleeq', 'TimesNewRoman', 'Tahoma')


def dump(pages):
    path, idx = pages
    out = []
    with pdfplumber.open(path) as pdf:
        for i in idx:
            out.append((i + 1, [(c['x0'], c['x1'], 595 - c['matrix'][5], c['fontname'].split('+')[1],
                                 round(c['size'], 1), c['text']) for c in pdf.pages[i].chars]))
    return out


def lines_of(chars):
    """Group characters into visual lines (top to bottom)."""
    rows = []
    for c in sorted(chars, key=lambda c: (c[2], c[0])):
        for r in reversed(rows[-6:]):
            if abs(r['b'] - c[2]) < 5:
                r['c'].append(c)
                break
        else:
            rows.append({'b': c[2], 'c': [c]})
    out = []
    for r in rows:
        cs = []
        for c in sorted(r['c'], key=lambda c: c[0]):    # drop overprinted "shadow" copies
            if not any(q[5] == c[5] and q[4] == c[4] and c[0] - q[0] < 1.2 for q in cs[-4:]):
                cs.append(c)
        ink = [c for c in cs if c[5].strip()]
        if not ink:
            continue
        arabic = sum(c[3].startswith(ARABIC_FONTS) for c in ink)
        text, prev = '', None
        for c in cs:
            ch = c[5]
            if c[3].startswith('AGA'):
                ch = AGA[ch] if ch.strip() else ch
            elif c[3].startswith('MCSP'):
                ch = 'ﷺ' if ch.strip() else ' '
            elif c[3].startswith('TraditionalArabic'):
                ch = '\u0001' if ch.strip() else ' '
            elif c[3].startswith('Wingdings'):
                ch = '•' if ch.strip() else ' '
            if prev and c[0] - prev[1] > 1.8 and not text.endswith(' '):
                text += ' '
            text += ch
            prev = c
        text = re.sub('\u0001[\u0001 ]*\u0001', 'رضي الله عنها', text)
        text = re.sub(r'(?<=\w)(?=[ﷺعسر][ل ])', '', text)
        # headings are overprinted (shadow effect), so collapse repeated honorifics
        for h in list(AGA.values()) + ['رضي الله عنها']:
            if h:
                text = re.sub(f'(?:{h} ?){{2,}}', h + ' ', text)
        text = re.sub(r'(?<=[ا-يﷺ])(?=[A-Za-z(])', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        text = re.sub(r'(?<=[ا-يﷺ]) (?=[,.;:?!])', '', text)
        latin = [c for c in ink if not c[3].startswith(ARABIC_FONTS)]
        main = max(set((c[3], c[4]) for c in (latin or ink)),
                   key=lambda k: sum((c[3], c[4]) == k for c in (latin or ink)))
        bi = sum('BoldItalic' in c[3] for c in ink) / len(ink)
        it = sum('Italic' in c[3] or 'AGA' in c[3] or 'MCSP' in c[3] for c in ink) / len(ink)
        out.append(dict(b=r['b'], x0=ink[0][0], x1=ink[-1][1], font=main[0], size=main[1],
                        text=text, arabic=arabic > len(ink) / 2, bi=bi, it=it))
    return sorted(out, key=lambda l: l['b'])


def kind(l):
    if l['arabic']:
        return 'arabic'
    if 'Biolinum' in l['font'] and l['size'] >= 13:
        return 'h1' if l['size'] >= 23 else 'h2' if l['size'] >= 17 else 'h3'
    if l['x0'] > 66 and l['x1'] < 356 and (l['bi'] > .4 or l['it'] > .6):
        return 'quote'
    if l['x0'] > 72 and l['x1'] < 356 and l['bi'] > .15:
        return 'quote'
    return 'body'


def join(a, b):
    return a + b if a.endswith('-') and not a.endswith(' -') else a + ' ' + b


def main(src, out):
    n = 408
    with Pool(4) as pool:
        pages = sorted(sum(pool.map(dump, [(src, range(k, n, 8)) for k in range(8)]), []))
    blocks, count = [], {}
    chap = None
    for pno, chars in pages:
        for c in CHAPTERS:
            if c[2] == pno:
                chap = c
        if chap is None:
            continue
        # running header/footer: Arial 8 web address, 10pt italic title, 10pt page number
        body = [c for c in chars if not (c[3] == 'Arial' and c[4] == 8)
                and not (c[4] == 10 and c[3].startswith('LinuxLibertineO') and c[2] < 60)]
        page_lines = lines_of(body)
        if sum(bool(re.search(r'\.{6,}', l['text'])) for l in page_lines) >= 3:
            continue                        # table of contents
        prev, first = None, True
        for l in page_lines:
            if l['size'] >= 30 or l['text'] == 'Contents':
                prev = None
                continue
            if l['size'] == 14 and l['font'] == 'LinuxLibertineO,Bold':
                continue
            k = kind(l)
            left = 44
            indent = l['x0'] - left > 12
            last = blocks[-1] if blocks and blocks[-1]['chapter'] == chap[0] else None
            cont = False
            if last and last['type'] == k:
                if prev is None or first:   # page break
                    if k == 'body':
                        cont = not indent and (last['_x1'] > 350 or not re.search(r'[.!?:”"’)]$', last['text']))
                    elif k == 'quote':
                        cont = not re.search(r'[.!?]["”’\')]*$', last['text']) or l['text'][:1].islower()
                    else:
                        cont = False
                else:
                    gap = l['b'] - prev['b']
                    if k == 'body':
                        cont = gap < 19 and not indent
                    elif k == 'quote':
                        cont = gap < 19
                    else:
                        cont = gap < 34
            if cont:
                last['text'] = join(last['text'], l['text'])
                last['_x1'] = l['x1']
                last['pages'][1] = pno + 1
            else:
                count[chap[0]] = count.get(chap[0], 0) + 1
                blocks.append(dict(id=f"{chap[0]}-{count[chap[0]]:04d}", chapter=chap[0], type=k,
                                   pages=[pno + 1, pno + 1], pdf_page=pno, text=l['text'], _x1=l['x1']))
            prev, first = l, False
    for b in blocks:
        del b['_x1']
        b['text'] = re.sub(r'\s+', ' ', b['text']).strip()
    json.dump(dict(chapters=[dict(id=c[0], title=c[1]) for c in CHAPTERS], blocks=blocks),
              open(out, 'w', encoding='utf8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
