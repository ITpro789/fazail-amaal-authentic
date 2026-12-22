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
* **Small wrong details stay with a correction; added events go.** A wrong name, place, number or turn of phrase that does not change what happened or what is taught stays, with the correction in `fidelity_note`. If the unsupported part adds an event, a saying, a reward, a ruling or a claim about the unseen, the sentence goes. A wrong detail that is a sentence of its own also goes.
* **A sentence that joins a sound core to an unsupported addition of that second kind goes as a whole.** The book's sentences are never rewritten or cut in the middle. Say in `note` what the sound part is, so that it can be found again.
* **When a remark about a chain is a dissent.** A grader who says of this hadith only "its isnad is weak", and who does not accept the text anywhere else, has graded it weak: that is a dissent. It is **not** a dissent when (a) the same scholar accepts the text elsewhere ("sahih li-ghayrihi", "sound hadith, weak isnad"), or (b) his remark is about a different route from the one cited, such as another Companion's report or another collection's chain, and he does not reject the text itself. This applies to al-Haythami's "in it is X, who is weak" as well. A scholar whose editions differ is taken at his verdict on the text as a whole.
* **A Companion's words given as the Prophet's.** If a saying is authentic only as the words of a Companion and the book attributes it to the Prophet ﷺ, it is rejected. If the book itself attributes it to the Companion, it is judged as his words.
* A scholar who only says "I did not find it" is recorded as `supporting`; the verdict is then `not_found` unless someone graded the text.
* A sentence that only explains or draws a ruling from a removed narration goes with it, even if the ruling may be right on other grounds. A ruling that stands on its own stays.

### Who counts as a recognised grader

* Classical: al-Tirmidhi, Ibn Khuzaymah, Ibn Hibban, al-Hakim **when al-Dhahabi agrees**, al-Bayhaqi, al-Mundhiri, al-Nawawi, al-Dhahabi, Ibn Kathir, al-'Iraqi, al-Haythami (only when he states a grade for the chain), al-Busiri, Ibn Hajar, al-Sakhawi, Ibn al-Jawzi, al-Suyuti.
* Modern: Ahmad Shakir, al-Albani, Shu'ayb al-Arna'ut, 'Abd al-Qadir al-Arna'ut, Husayn Salim Asad, Zubair Ali Zai, Wasiullah Abbas, Muqbil al-Wadi'i, al-A'zami, Sa'd al-Shathri, Salim al-Hilali.
* For reports of the Sirah and the Companions, also the authors of the verified Sirah works: Ibrahim al-'Ali (Sahih al-Sirah al-Nabawiyyah) and Muhammad ibn Tahir al-Barzanji (Sahih wa Da'if Tarikh al-Tabari), where they state a grade.

* Other classical hadith masters who state a grade: Ibn 'Abd al-Hadi and Ibn al-Qayyim count both ways. For any other classical hadith master (for example Mughaltay, Abu Musa al-Madini, al-Daraqutni, Abu Hatim), an explicit rejection counts as a rejection, and an acceptance on its own is only `supporting`.

An objection that is known only because another scholar reports it in order to answer it does not count as a dissent. (Example: Ibn Hajar mentions that Ibn Hazm weakened a narration and replies in the same line that the narrator is truthful.) Record it as `supporting` and say so in `note`.

If a scholar calls one route weak and adds that its supporting routes are weak as well, he has rejected the text, and that is a dissent. It is not one if the route cited here is sound by his own standards or is not among the routes he weighed; say which in `note`.

Where the book says only "it is stated in one Hadith", without naming the Prophet ﷺ, and the text is authentic as the words of a Companion, it stays, marked `differs`, and the note must open by saying whose words they are. (Hadith scholars also use the word for reports of the Companions.) Where the book says that the Prophet ﷺ said it, it goes.

Inclusion in Sahih Ibn Hibban or Sahih Ibn Khuzaymah without a stated grade is `supporting` only.

**The early critics** (al-Bukhari, Abu Hatim, Abu Zur'ah, Ahmad, al-Nasa'i, al-Daraqutni and their like) often judge a route and not a text. Their remarks are read in their own books with `tools/critics_scan.py`.

* If one of them says that a narration is false, unsound or munkar, or that the correct version is mursal or only a Companion's words, he rejects the route he is speaking of. If the narration cited here comes by that route, first look for another graded route that he does not fault and cite that. If there is none, it is a dissent.
* If he only corrects a name in the chain, or prefers one connected route to another ("this is a mistake, it is from 'A'ishah"), the hadith stands. Cite the route he prefers.
* al-Musnad al-Musannaf al-Mu'allal (book 16953) is used to find these remarks. The verdicts of its own editors ("we say: its chain is weak") are `supporting` only.

The gradings in al-Risalah's edition of al-Mustadrak (book 1424) are the work of Shu'ayb al-Arna'ut's students, as he says himself in its foreword. They must not be given under his name. Write "The al-Risalah editors of al-Mustadrak", as `supporting`.

A scholar's later verdict replaces his earlier one. (Zubair Ali Zai's grades in the English Darussalam editions are replaced by his own published notes where the two conflict.) List only the later one and mention the earlier one in `note`. When the English dataset and his own later book disagree, the book wins.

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

## Where the lookups were made

Gradings were read in an offline library so that every quotation could be checked by script. It was built from public data:

* Hadith collections with English translations and graders: `fawazahmed0/hadith-api` (GitHub), `meeAtif/hadith_datasets` (Hugging Face, for sunnah.com links), `alcoder01/Hadith_Books` (Hugging Face), and HadeethEnc.com.
* 97 works of the scholars from al-Maktabah al-Shamilah through `mundiah/shamela-db` (Hugging Face). Page ids are the same as on the website, so each citation links to `https://shamela.ws/book/<book>/<page>`. Their titles are in `data/library.json`.
* The Qur'an: Tanzil Uthmani text.

A few works that are not in the library were read online. `tools/check_web.py` fetches those pages and confirms the quotations.

The hadith-api data credits Muhammad Muhyi al-Din Abd al-Hamid, Muhammad Fuad Abd al-Baqi, Abu Ghuddah and Ahmad Shakir with gradings that match al-Albani's 98 to 99 times in 100, and the ones it credits to Bashar Awwad mostly repeat al-Tirmidhi's own. All five were removed from the library before any checking began.
