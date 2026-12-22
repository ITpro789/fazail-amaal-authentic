#!/usr/bin/env python3
"""Check data/app_book.json against the decisions, without using the build script.

Confirms that every kept sentence of the book is in the app, whole, once and in order; that no removed sentence is;
that every narration a passage rests on is shown on the same page; and that grades, sources and graders match the decisions.

  check_app.py            needs work/, data/book.json and data/app_book.json only (not the reference library)
"""
import json, re, sys
from collections import Counter
from pathlib import Path
R = Path(__file__).resolve().parent.parent
GOOD, NOTE = {'sahih', 'hasan'}, 'supporting'
load = lambda p: json.load(open(R / p, encoding='utf8'))
squeeze = lambda s: re.sub(r'\s+', '', s.replace('[…]', ''))
err = []


def accepted(n):
    """Authentic, with no recorded objection. (Written separately from validate.decide on purpose.)"""
    say = {g['norm'] for g in n.get('gradings', [])} - {NOTE}
    if (n.get('source') or {}).get('coll') in ('bukhari', 'muslim') and n['verdict'] in GOOD:
        return True
    return bool(say & GOOD) and not say - GOOD and n['verdict'] in GOOD


def sentences(spec, n):
    if spec == 'all':
        return range(1, n + 1)
    out = []
    for part in str(spec).split(','):
        a, _, b = part.partition('-')
        out += range(int(a), int(b or a) + 1)
    return out


def main():
    app, book = load('data/app_book.json'), load('data/book.json')
    N, B = {}, {}
    for f in sorted((R / 'work').glob('*.json')):
        if f.name.endswith('.review.json') or not f.name.endswith('.final.json') and f.with_name(f.stem + '.final.json').exists():
            continue
        d = json.load(open(f, encoding='utf8')); N.update(d['narrations']); B.update(d['blocks'])
    count = Counter()
    for ch in book['chapters']:
        pages = next(c for c in app['chapters'] if c['id'] == ch['id'])['sections']
        want, gone = [], []
        for b in book['blocks']:
            if b['chapter'] != ch['id'] or b['id'] not in B or b['type'] == 'arabic':
                continue
            fate = {}
            for p in B[b['id']]:
                keep = 'drop' not in p and all(accepted(N[k]) for k in p.get('needs', []))
                for i in sentences(p['s'], len(b['s'])):
                    if i in fate:
                        err.append(f"{b['id']} sentence {i} is decided twice")
                    fate[i] = keep
            if set(fate) != set(range(1, len(b['s']) + 1)):
                err.append(f"{b['id']}: a sentence has no decision")
            for i in sorted(fate):
                if b['type'][0] != 'h':
                    (want if fate[i] else gone).append((f"{b['id']}:{i}", squeeze(b['s'][i - 1])))
        text = squeeze(''.join(x['text'] for s in pages for x in s['blocks']))
        if text != ''.join(t for _, t in want):
            pos = 0
            for k, t in want:
                j = text.find(t, pos)
                if j != pos:
                    err.append(f"{ch['id']}: the app text stops matching the book at {k}: {text[pos:pos + 60]!r}"); break
                pos += len(t)
            else:
                err.append(f"{ch['id']}: the app has extra text at the end: {text[pos:pos + 60]!r}")
        stay = ''.join(t for _, t in want)
        err.extend(f'{k}: removed, but its words are in the app: {t[:60]}' for k, t in gone if len(t) > 25 and t in text and t not in stay)
        count.update(kept=len(want), removed=len(gone))
        for s in pages:
            cards = [k for x in s['blocks'] for k in x['e']]
            count['pages'] += 1; count['cards'] += len(cards)
            if len(cards) != len(set(cards)):
                err.append(f"{s['id']}: a card is shown twice")
            for x in s['blocks']:
                for k in x['n'] + x['b']:
                    if k not in app['narrations']:
                        err.append(f"{s['id']} {x['id']}: {k} has no evidence in the app")
                if x['t'] == 'narration' and not (x['n'] and set(x['n']) <= set(cards)):
                    err.append(f"{s['id']} {x['id']}: narration without its card on the page")
                if x['t'] == 'narration' and not x['text'] and not x['e']:
                    err.append(f"{s['id']} {x['id']}: empty passage")
    used = {k for c in app['chapters'] for s in c['sections'] for x in s['blocks'] for k in x['n'] + x['b']}
    if used != set(app['narrations']):
        err.append(f"evidence in the app that no passage uses: {sorted(set(app['narrations']) - used)[:5]}")
    for k, v in app['narrations'].items():
        n = N[k]
        say = {g: {x['who'] for x in n.get('gradings', []) if x['norm'] == g} for g in GOOD}
        best = 'sahih' if n['source'].get('coll') in ('bukhari', 'muslim') or len(say['sahih']) > len(say['hasan'] - say['sahih']) else 'hasan'
        if v['grade'] != best:
            err.append(f"{k}: the app says {v['grade']}, the gradings say {best}")
        if not accepted(n):
            err.append(f'{k}: in the app but not accepted')
        if [x['who'] for x in v['gradings']][-len(n.get('gradings', [])) or 99:] != [x['who'] for x in n.get('gradings', [])]:
            err.append(f'{k}: the graders differ from the decisions')
        if not v['url'].startswith('https://') or not v['cite'] or not v['ar']:
            err.append(f'{k}: source, link or Arabic is missing')
        num = n['source'].get('num')
        if num and n['source']['coll'] != 'muslim' and not n['source'].get('cite') and not v['cite'].endswith(f' {num}'):
            err.append(f"{k}: the app cites {v['cite']}, the decision {num}")
        if v['fidelity'] != n.get('fidelity'):
            err.append(f'{k}: the note on the wording differs')
    for e in err[:40]:
        print('ERROR', e)
    print(dict(count), 'narrations', len(app['narrations']), 'draft' if app['meta']['draft'] else 'final', '|', len(err), 'errors')
    sys.exit(bool(err))


if __name__ == '__main__':
    main()
