# Working instructions for the agents

Read `docs/METHODOLOGY.md` first. It holds the rules. This file holds the mechanics.

## Tools

`python3 tools/ref.py` (run it bare for help) searches 54,645 hadith and 487,896 pages of 87 scholarly works offline. Put many queries in one call with a lone `+` between them. Search Arabic with 4 to 8 distinctive words of the *expected Arabic text*; the search ignores vowels and falls back to partial matches.

Books you will use most (`-b ID`):
171 Sahih al-Targhib, 179 Da'if al-Targhib (al-Albani, grade printed in [brackets] before each hadith) | 21659 Sahih wa Da'if al-Jami' | 9442 al-Silsilah al-Sahihah | 12762 al-Silsilah al-Da'ifah | 8360 Mishkat with al-Albani's grades | 22592 Irwa' al-Ghalil | 25794 Musnad Ahmad, al-Arna'ut (gradings in footnotes at the page bottom) | 1729 Sahih Ibn Hibban, al-Arna'ut | 641 al-Ta'liqat al-Hisan (al-Albani on Ibn Hibban) | 117359 Abu Dawud, 98138 Ibn Majah and 1363 al-Tirmidhi, all al-Arna'ut | 1424, 2266 al-Mustadrak (2266 has al-Dhahabi's notes) | 61 Majma' al-Zawa'id | 21550 al-'Iraqi on the Ihya' | 23177 al-Maqasid al-Hasanah | 882, 2671, 1432, 7351 fabricated and very weak hadith | 592 Sahih al-Sirah (al-Albani), 13606 and 123671 authentic Sirah works, 23659 Fiqh al-Sirah with al-Albani's notes, 145435 Sahih wa Da'if Tarikh al-Tabari | 13136 Fada'il al-Sahabah (this copy has no gradings) | 333 Ibn Abi Shaybah, al-Shathri (grades in footnotes) | 9767 al-Isabah, 10906 Siyar (al-Arna'ut notes), 9351 Ibn Sa'd, 8376 al-Bidayah, 23833 Ibn Hisham | 10660 Shu'ab al-Iman | 12520 Abu Ya'la and 21795 al-Darimi (Husayn Salim Asad) | 1462, 684, 18124 on durood.

`WebSearch` is available for stubborn cases (search the Arabic text plus "الألباني" or "الدرر السنية"). A web-only citation must have a URL and an exact quote you saw.

For every narration, look at both the "sahih" and the "da'if" side before deciding. Do not decide from memory: memory is only for guessing what to search.

## Output: `work/<BATCH>.json`

```json
{
 "batch": "SAL1",
 "narrations": {
  "SAL-N102": {
   "title": "Sins fall like leaves (Abu Dharr)",
   "source": {"book": 25794, "pid": 17771, "ar": "exact Arabic copied from that page", "en": "your faithful translation", "cite": "Musnad Ahmad 21556"},
   "also": ["al-Mundhiri, al-Targhib 384"],
   "gradings": [
    {"who": "al-Albani", "grade": "Hasan li-ghayrihi", "norm": "hasan", "ref": {"book": 171, "pid": 274}, "quote": "٣٨٤ - (٢) [حسن لغيره] وعن أبي ذَرٍّ"}
   ],
   "verdict": "hasan",
   "fidelity": "minor", "fidelity_note": "The source says winter, the book says autumn."
  }
 },
 "blocks": {
  "SAL-0009": [{"s": "all", "role": "heading"}],
  "SAL-0010": [{"s": "all", "role": "narration", "needs": ["SAL-N102"]}],
  "SAL-0011": [{"s": "all", "role": "commentary", "needs": ["SAL-N102"]}],
  "SAL-0012": [{"s": "1-3", "role": "commentary"}, {"s": "4", "drop": "unsourced", "why": "..."}]
 }
}
```

**source**: for the six books, Malik, Riyad al-Salihin, al-Adab al-Mufrad and so on use `{"coll": "bukhari", "num": "8"}`; the Arabic, English and link are filled in from the library. Choose the narration closest to the book's wording, and prefer Bukhari or Muslim. For anything else use the `book` form shown above. `ar` must be copied exactly from the page (no `...`), and `en` is your own faithful translation of `ar`. Do not use Mishkat, Riyad, al-Targhib or HadeethEnc as the source when the original collection is in the library.

If a long story needs more than one report, make one narration per report and list all of them in `needs`.

**gradings**: `norm` is one of `sahih`, `hasan`, `weak`, `very_weak`, `fabricated`, `no_basis`, `supporting`. `ref` is `{"book","pid"}` with a `quote` copied exactly from that page (10 to 200 characters, containing the grade), or `{"coll","num"}` when `ref.py` printed that scholar's name in the GRADES line (no quote needed), or `{"url"}` with a `quote`. For Bukhari and Muslim no grading is needed. List dissenting gradings honestly: the script uses them to detect a dispute. Two scholars are plenty when all agree. For "Isnaad Daif" from Zubair Ali Zai where the same meaning is sound by another route, cite the other route as the source and explain in `note`.

In the GRADES line, "Zubair Ali Zai" and "Zubair Ali Zai (Darussalam ed.)" are the same person. The plain entry matches the reasoning he published himself and replaces the Darussalam one, so if they conflict follow the plain entry (weak there = a dissent; sound there = an acceptance). His own words are at `https://en.tohed.com/hadith/<ibn-majah|abu-dawud|tirmidhi|nasai>/<number>/`; read them whenever a decision rests on him alone, because he sometimes adds that the hadith is sound by another route. Ignore "sunnah.com label". Al-Tirmidhi's own verdict is at the end of his Arabic text; `{"who":"al-Tirmidhi","grade":"Hasan sahih","norm":"sahih","ref":{"coll":"tirmidhi","num":"..."},"quote":"هذا حديث حسن صحيح"}`.

**verdict**: `sahih`, `hasan`, `weak`, `very_weak`, `fabricated`, `disputed`, `not_found`. Record rejected narrations too, with the evidence for rejecting them, because reviewers will want to see why. For `not_found`, `source` may be null; list what you searched in `note`.

**blocks**: every block and every sentence number must appear exactly once. `s` is `"all"`, `"3"` or `"2-5"`. Each piece has either
* `role` (`heading`, `narration`, `commentary`, `verse`) with `needs` listing the narrations it depends on. If any of them is rejected the script removes the piece by itself, so still give `role` and `needs` for text about rejected narrations rather than `drop`; or
* `drop` with a reason code (`weak`, `fabricated`, `disputed`, `unsourced`, `saint_story`, `depends_on_removed`, `incoherent_remainder`, `factual_error`, `layout`) and a short `why` in plain English. `incoherent_remainder` is for words that mislead or cannot be understood once their surroundings are gone. A sound hadith is not dropped because its sentence opens with "Firstly" or "The second thing": keep it with a `note` that the list was removed.

`verse` pieces need `"quran": "3:110"` (or a range). Add `"note"` if the book's reference is wrong or its translation is off. `<arabic>` blocks are garbled in the PDF: give the verse reference, or `needs` plus `role: narration`, or, for a du'a, `needs` pointing at a narration whose source holds that Arabic.

Headings stay as `heading` (with `needs` if the heading itself reports a narration); the script drops a heading when nothing under it survives or when one of its `needs` is rejected. A heading that itself makes a claim that fails should be dropped.

Narration ids are `<CHAPTER>-N<batch digit><two or three digits>`, for example `SAL-N201` in batch SAL2, so they never collide.

Write the JSON with a small Python script if that is easier. Then run `python3 tools/validate.py work/<BATCH>.json` and fix every ERROR. Never alter a quote just to make it pass: go back and copy what the page really says.

## Notes from the first finished batches

* The dataset numbers Muslim differently from sunnah.com. `ref.py sn muslim 2750` looks a hadith up by its sunnah.com number; `ref.py h muslim 2750` uses the dataset's own. In `source` and `ref` use the dataset number (the build converts it). In `also`, `note`, `fidelity_note` and `cite`, which are printed as you write them, use the number in the sunnah.com URL.
* The dataset's al-Albani grades sometimes conflict with his books (for example Tirmidhi 4). Where a grade matters, check it in his books: 10, 179, 21659, 9442, 12762, 22592.
* Before accepting anything from outside al-Bukhari and Muslim, search al-Shathri's Ibn Abi Shaybah (book 333) as well: his footnotes often disagree, and they are easy to miss.
* `ref.py` output above about 30 KB is cut off, so keep each call small.
* "Jayyid" (good) for a chain or hadith is `norm: "hasan"`.
* al-Bukhari also contains hanging reports, without a connected chain ("al-Layth said...", "it is mentioned from..."). They are not "in his Sahih" in the usual sense. Look for the connected version, in his book or elsewhere, and cite that.
* `gradings` holds verdicts on this text only. A remark about a different route goes in `note`, because the script treats every weak entry in `gradings` as a dissent.
* A recognised scholar's bare "it is mursal" or "its chain is broken" counts as weak.
* When al-Albani's works disagree, his full studies (al-Sahihah, al-Da'ifah, Irwa', Sahih and Da'if al-Targhib) outweigh the short marks in Mishkat and the one-word grades in the dataset.
* Before finishing, run both scans for your batch and read the leads: `tools/dissent_scan.py` (later graders) and `tools/critics_scan.py` (the early critics).
* Mishkat (book 8360) marks some hadiths "لم تتم دراسته" (not yet studied). That is not a grade.
