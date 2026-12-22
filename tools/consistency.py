#!/usr/bin/env python3
"""Find narrations that two sections treat differently.

The book quotes many hadiths more than once, and each section was checked by different agents. Lists
  1. the same source text with different verdicts,
  2. the same scholar's grading of the same page recorded in two ways,
  3. narrations with near-identical English or Arabic in the source and different verdicts.
Usage: python3 tools/consistency.py
"""
import collections, glob, json, re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
OK = ('sahih', 'hasan')


def load():
    out = {}
    files = {Path(f).name.split('.')[0]: f for f in glob.glob(str(R / 'work/*.json')) if re.fullmatch(r'[A-Z]{3}\d\.json', Path(f).name)}
    files.update({Path(f).name.split('.')[0]: f for f in glob.glob(str(R / 'work/*.final.json'))})
    for f in files.values():
        out.update(json.load(open(f, encoding='utf8'))['narrations'])
    return out


def where(s):
    return tuple(sorted((k, str(v)) for k, v in s.items() if k not in ('ar', 'en', 'en_by', 'url', 'cite', 'also')))


def words(s):
    s = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]', '', s or '')
    s = re.sub('[إأآٱ]', 'ا', s)
    return re.findall(r'\w+', s)


def grams(s, n=4):
    w = words(s)
    # the last part of an Arabic report is the text itself; the chain of names comes first
    w = w[-60:]
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def main():
    N = load()
    by = collections.defaultdict(list)
    for k, n in N.items():
        if n.get('source'):
            by[where(n['source'])].append(k)
    print('# same source, different verdict')
    for ks in by.values():
        if len({N[k]['verdict'] in OK for k in ks}) > 1 or len({N[k]['verdict'] for k in ks}) > 1:
            print('  ', ' | '.join(f"{k} {N[k]['verdict']}: {N[k]['title'][:60]}" for k in ks))
    print('# same scholar, same page, different grade')
    g = collections.defaultdict(lambda: collections.defaultdict(set))
    for k, n in N.items():
        for x in n.get('gradings', []) + n.get('against', []):
            if isinstance(x.get('ref'), dict) and x.get('norm') and x.get('quote'):
                g[(x['who'], where(x['ref']), x['quote'])][x['norm']].add(k)
    for (who, _, q), v in g.items():
        if len(v) > 1:
            print('  ', who, {a: sorted(b) for a, b in v.items()}, q[:60])
    print('# near-identical text, different verdict')
    G = {k: grams((n.get('source') or {}).get('ar')) for k, n in N.items()}
    idx = collections.defaultdict(set)
    for k, s in G.items():
        for t in s:
            idx[t].add(k)
    seen = collections.Counter()
    for t, ks in idx.items():
        if len(ks) < 25:
            for a in ks:
                for b in ks:
                    if a < b:
                        seen[a, b] += 1
    for (a, b), c in seen.most_common():
        small = min(len(G[a]), len(G[b]))
        if small and c / small > .45 and (N[a]['verdict'] in OK) != (N[b]['verdict'] in OK):
            print(f"   {c}/{small} {a} {N[a]['verdict']}: {N[a]['title'][:55]} | {b} {N[b]['verdict']}: {N[b]['title'][:55]}")


if __name__ == '__main__':
    main()
