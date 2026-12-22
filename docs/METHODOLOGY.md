# How narrations are checked

This file is the rulebook for both the authenticating agent and the reviewing agent. The app and the Markdown are generated from their output.

**Nobody here grades a hadith.** The agents look up what recognised hadith scholars have already published, quote it, and link to it. If no such grading can be found, the narration is left out.

## 1. What stays

A narration stays only if one of these holds:

1. Its text is in **Sahih al-Bukhari** or **Sahih Muslim** as a full (connected) report, not a chapter heading or a mu'allaq note; or
2. At least one recognised scholar graded it **sahih** or **hasan** (including *li-ghayrihi*), **and** no recognised scholar found graded it weak.

It is removed if it is weak, very weak, fabricated, baseless, disputed (one recognised scholar accepts it, another rejects it), or if no source or grading can be found.

This applies to sayings of the Prophet ﷺ, to stories and sayings of the Sahabah and Tabi'in, and to claims such as "it is mentioned in a hadith that...".

### Judging the text, not one chain

Scholars often call one chain weak and the text sound because of other chains. What counts is their verdict on the **text**.

* "إسناده ضعيف" followed by "حديث صحيح" / "صحيح لغيره" / "حسن لغيره" counts as accepted.
* If a text is weak in one collection but the *same meaning* is sound in another, cite the sound route.
* A plain "Da'if" or "Isnaad Da'if" with nothing sound to cite for the same meaning is a rejection. If someone else accepts it, it is **disputed** and goes.
* The criticism has to be about the wording the book quotes. A weak *addition* removes the addition only.

### The grade shown

A narration in al-Bukhari or Muslim is shown as Sahih. Any other accepted narration is shown as Sahih only when more of the scholars quoted call it sahih than hasan; otherwise it is shown as Hasan. Every individual grading is listed in full underneath.

### Rulings made during the work

* **One dissent is enough.** If a single recognised scholar rejects the text and nothing sound can be cited for the same meaning, it is disputed, however many others accept it. Shaykh al-Shathri's footnotes in Ibn Abi Shaybah count like anyone else's, even where they rest on a general view of a chain (for example 'Asim from Zirr). Disputed narrations are listed separately in `markdown/92-disputed.md` so that they can be restored.
* **Mursal reports** (the chain stops at a Tabi'i) are not accepted because the chain is sound "up to" him. A recognised scholar must have accepted the text itself.
* A wrong name or detail inside an otherwise authentic sentence stays, with a correction in `fidelity_note`. If it is a separate sentence, it goes.

* **A sentence that joins a sound core to an unsupported addition goes as a whole.** The book's sentences are never rewritten or cut in the middle. Say in `note` what the sound part is, so that it can be found again.
* **A weak grade given to one chain is not a rejection of the text** if the same scholar accepts the text through another chain, or if the grade is plainly about a different route. Cite the route that is accepted.
* **Remarks about one route.** "In its chain is X, who is weak" (common in al-Haythami) and "its isnad is weak" speak of that route. They make a narration weak when nobody accepts the text, but they do not turn it into a dispute when a recognised scholar accepts the text with its other routes. A scholar whose editions differ is taken at his verdict on the text as a whole.
* **A Companion's words given as the Prophet's.** If a saying is authentic only as the words of a Companion and the book attributes it to the Prophet ﷺ, it is rejected. If the book itself attributes it to the Companion, it is judged as his words.
* A scholar who only says "I did not find it" is recorded as `supporting`; the verdict is then `not_found` unless someone graded the text.
* A sentence that only explains or draws a ruling from a removed narration goes with it, even if the ruling may be right on other grounds. A ruling that stands on its own stays.

### Who counts as a recognised grader

* Classical: al-Tirmidhi, Ibn Khuzaymah, Ibn Hibban, al-Hakim **when al-Dhahabi agrees**, al-Bayhaqi, al-Mundhiri, al-Nawawi, al-Dhahabi, Ibn Kathir, al-'Iraqi, al-Haythami (only when he states a grade for the chain), al-Busiri, Ibn Hajar, al-Sakhawi, Ibn al-Jawzi, al-Suyuti.
* Modern: Ahmad Shakir, al-Albani, Shu'ayb al-Arna'ut, 'Abd al-Qadir al-Arna'ut, Husayn Salim Asad, Zubair Ali Zai, Wasiullah Abbas, Muqbil al-Wadi'i, al-A'zami, Sa'd al-Shathri, Salim al-Hilali.

* Other classical hadith masters who state a grade: Ibn 'Abd al-Hadi and Ibn al-Qayyim count both ways. For any other classical hadith master (for example Mughaltay, Abu Musa al-Madini, al-Daraqutni, Abu Hatim), an explicit rejection counts as a rejection, and an acceptance on its own is only `supporting`.

A scholar's later verdict replaces his earlier one. List only the later one and mention the earlier one in `note`. When the English dataset and his own later book disagree, the book wins.

Not enough on its own (`"norm":"supporting"`): al-Hakim alone; "its narrators are trustworthy" (رجاله ثقات / رجاله رجال الصحيح); inclusion in Riyad al-Salihin, Mishkat or Hayat al-Sahabah; silence.

**Editors who did not grade** must never be cited as graders: Muhammad Muhyi al-Din Abd al-Hamid, Muhammad Fuad Abd al-Baqi, Abu Ghuddah. A popular dataset credits them with gradings that are really al-Albani's.

## 2. What happens to everything else

| Text | Rule |
|---|---|
| Qur'an verse | Stays. Arabic comes from the Uthmani text, and the reference is corrected if the book has it wrong. |
| Explanation or advice by the author | Stays word for word, unless it depends on a removed narration. |
| Explanation of a removed hadith | Goes with the hadith. |
| Sentence inside commentary that quotes a narration | Must pass section 1, or that sentence goes. |
| Scholarly opinion ("the Ulama say...") giving a ruling or an explanation | Stays if it is not a report of an event or of an unseen reward or punishment. |
| Unseen matters (exact rewards, punishments, what angels do) stated as fact | Needs an authentic narration or verse, or it goes. |
| Stories, dreams and feats of later saints, scholars and kings | Go, unless a recognised scholar authenticated the report. |
| Story of the Sahabah | Every sentence must be covered by an authentic narration. Unsupported details go. |

Text is never reworded. The smallest unit that can be removed is one sentence. If what is left would be misleading or make no sense, remove more.

## 3. Differences in wording

The book is a simplified translation. For each kept narration compare it with the source:

* `matches`: same meaning.
* `minor`: small differences that do not change the meaning.
* `differs`: something is added, missing or changed. Say exactly what in `fidelity_note`. If the added part is a separate sentence with no authentic source, drop that sentence.

## 4. Two agents

1. The **authenticator** decides every sentence of a batch and records sources.
2. The **reviewer**, a separate agent, looks up each narration again, tries to prove the decision wrong, and records corrections.
3. `tools/validate.py` then checks by machine that every quoted grading really is on the cited page, that every sentence of the book has a decision, and that the inclusion rule was applied exactly.
4. If the two agents cannot settle a point with evidence, the narration is removed.
