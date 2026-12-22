#!/usr/bin/env python3
"""Number every sentence of every block and cut the book into review batches."""
import json, re
from pathlib import Path
R = Path(__file__).resolve().parent.parent
ABBR = r'(?<!\bi\.e)(?<!\be\.g)(?<!\bviz)(?<!\betc)(?<!\bvol)(?<!\bMr)(?<!\bDr)(?<!\bNo)(?<!\bno)'


def sentences(t):
    parts = re.split(ABBR + r'(?<=[.!?])(?=[\s"”’\')\]])([\s"”’\')\]]*?)(?<=\s)(?=["“‘\'(\[]*[A-Z0-9])', t)
    # keep trailing quote marks with the sentence they close
    out, i = [], 0
    while i < len(parts):
        s = parts[i] + (parts[i + 1] if i + 1 < len(parts) else '')
        out.append(s); i += 2
    out = [s for s in out if s]
    assert ''.join(out) == t
    merged = []
    for s in out:
        if merged and len(s.strip()) < 4:
            merged[-1] += s
        else:
            merged.append(s)
    return merged


def main():
    d = json.load(open(R / 'data/source_blocks.json', encoding='utf8'))
    for b in d['blocks']:
        b['s'] = [b['text']] if b['type'][0] == 'h' or b['type'] == 'arabic' else sentences(b['text'])
    json.dump(d, open(R / 'data/book.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    target = dict(SAH=7, SAL=3, QUR=3, ZIK=3, DUR=2, RAM=3, TAB=2)
    for ch, n in target.items():
        bl = [b for b in d['blocks'] if b['chapter'] == ch]
        tot = sum(len(b['text'].split()) for b in bl)
        cuts, acc, cur = [], 0, []
        for b in bl:
            if acc >= tot / n and b['type'] in ('h1', 'h2', 'h3') and len(cuts) < n - 1:
                cuts.append(cur); cur, acc = [], 0
            cur.append(b); acc += len(b['text'].split())
        cuts.append(cur)
        for i, c in enumerate(cuts, 1):
            L = [f"# Batch {ch}{i} ({c[0]['id']} .. {c[-1]['id']})", '']
            for b in c:
                tag = f"[{b['id']}] <{b['type']}> p.{b['pages'][0]}"
                if b['type'] == 'arabic':
                    L.append(f"{tag} (Arabic text, garbled in the PDF: {b['text'][:160]})")
                else:
                    L.append(tag); L += [f"  {k}| {s.strip()}" for k, s in enumerate(b['s'], 1)]
            (R / f'work/{ch}{i}.txt').write_text('\n'.join(L), encoding='utf8')
            print(f'{ch}{i}', len(c), 'blocks', sum(len(b['text'].split()) for b in c), 'words')


main()
