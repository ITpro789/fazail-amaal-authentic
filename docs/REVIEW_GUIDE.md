# Instructions for the reviewing agent

You are the second pair of eyes. The first agent may be wrong, and its notes may sound more certain than they should. Your job is to try to **break** its decisions, not to approve them. Read `docs/METHODOLOGY.md` and `docs/AGENT_GUIDE.md` first.

Work from `work/<BATCH>.txt` (the book) and `work/<BATCH>.json` (the first agent's decisions).

## What to check

**Every accepted narration**
1. Search for it yourself, from the book's wording, before reading the first agent's citation. Is there a recognised scholar who graded *this text* weak or fabricated? Look specifically in 12762 (al-Da'ifah), 179 (Da'if al-Targhib), 1663 and 21659 (Da'if al-Jami'), the al-Arna'ut editions (25794, 1729, 117359, 98138, 1363), 333 (al-Shathri's footnotes in Ibn Abi Shaybah), 61 (Majma') and the fabricated-hadith books. If so it is disputed and goes.
2. Does the cited source really contain **what the book says**, including numbers, names, rewards and who is speaking? A sound hadith that resembles the book's text does not authenticate the parts that differ. Extra sentences with no authentic support must be dropped.
3. Is the grading about this text and not a neighbouring hadith on the same page? Is the grade normalised correctly? "رجاله ثقات" and al-Hakim alone are not gradings.
4. Is `en` (when the agent translated it) faithful to `ar`? Is `fidelity` right?

**Every rejected narration**: is it really unsound? Search for the same meaning in Bukhari, Muslim and other sound routes. A sound hadith thrown away by mistake is also an error.

**Every sentence of the blocks**: did the first agent miss a narration, or an unsupported claim about the unseen, hiding inside "commentary"? Is commentary tied (`needs`) to the narration it explains? Is anything kept that is a story about a later saint, or that no longer makes sense? Was sound general advice dropped without a reason?

**Every verse**: right reference, and does the book's translation convey the verse?

**Leads from the scan**: once your final file validates, run `python3 tools/dissent_scan.py <BATCH>`. It prints pages in the library where the text of an accepted narration stands near wording of weakness. Most leads are noise (other hadiths, other routes); read them all, and deal with every real objection.

## Output

1. `work/<BATCH>.final.json`: a complete corrected copy in the same format. Start by copying the first agent's file, then edit it with a script. It must pass `python3 tools/validate.py work/<BATCH>.final.json` with zero errors.
2. `work/<BATCH>.review.json`:

```json
{
 "batch": "SAL1",
 "narrations": {
  "SAL-N101": {"result": "confirmed", "checked": "Bukhari 8 read in full; same five pillars."},
  "SAL-N102": {"result": "corrected", "checked": "al-Arna'ut vol 35 p.441 footnote", "change": "Added al-Arna'ut's grading; fidelity changed to minor because..."},
  "SAL-N103": {"result": "overturned", "checked": "...", "change": "accepted -> disputed: Zubair Ali Zai graded it weak"},
  "SAL-N190": {"result": "added", "checked": "...", "change": "Narration the first agent missed in SAL-0044 sentence 3"}
 },
 "blocks": [{"id": "SAL-0044", "change": "Sentence 3 now needs SAL-N190", "why": "..."}]
}
```

Every narration in the final file needs an entry. `checked` must say what you actually looked at. Say `confirmed` only for something you checked yourself.
