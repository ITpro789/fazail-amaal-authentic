# Fazail-e-Amaal: Authenticated Selections

An offline Android app, and the same content in Markdown, made from the abridged English *Fazail-e-Amaal* of Shaykh Muhammad Zakariyya Kandhlawi. Only narrations that recognised hadith scholars graded **sahih** or **hasan** are kept. Each one shows its source, who authenticated it, and where that grading can be read.

**This is an edited selection, not the author's complete book.** The gradings were looked up and quoted by AI agents. No hadith scholar has reviewed the result, so please check anything important against the linked source.

## Where things are

| Path | What it holds |
|---|---|
| [`markdown/`](markdown/README.md) | The kept text with full evidence, everything that was removed and why, and the disputed narrations with both sides. **Reviewers, start here.** |
| [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) | The rules: what counts as authentic, who counts as a grader, what happens when scholars disagree |
| `work/*.final.json` | The decision for every sentence and narration, after review |
| `work/*.review.json` | What the second agent checked and changed |
| `data/` | The book text split into numbered blocks, and the generated app data |
| `tools/` | Extraction, lookup, validation and build scripts |
| `android/` | The app (Kotlin, Jetpack Compose) |

## How it was checked

1. The book was split into numbered sentences by script, so its wording is never retyped.
2. One agent looked up every narration in the hadith collections and the scholars' own books, and recorded each grading with a quotation and page.
3. A second agent tried to overturn those decisions.
4. A script confirmed that every quoted grading is on the cited page, and two more searched the later scholars' books and the early critics' books for objections that both agents could have missed. A further agent read what the second search found.
5. The app and the Markdown are generated from the reviewed decisions, so they always agree. `tools/check_app.py` compares the app's text with the book and the decisions separately: every kept sentence is there, in order, and no removed sentence is.

If scholars disagree about a narration, it is left out and listed in the `markdown/92-disputed` files with both sides. The first table there shows what was removed because of a single scholar.

## Build the app

You need JDK 17 or newer and the Android SDK (platform 36).

```
cd android
./gradlew :app:assembleDebug          # app/build/outputs/apk/debug/
./gradlew :app:testDebugUnitTest      # checks the data, and that source, grade and scholars are on the screen
./gradlew :app:recordRoborazziDebug   # screenshots in app/build/shots/
```

A signed release needs `android/keystore.properties`, which is not in this repository:

```
storeFile=/path/to/key.jks
storePassword=...
keyAlias=...
keyPassword=...
```

To change a decision, edit the entry in `work/*.final.json`, then run `python3 tools/build_outputs.py` and `python3 tools/check_app.py`, and rebuild the app. `check_app.py` needs only this repository. The other tools, `build_outputs.py` included, need the offline reference library (about 1.5 GB), which is too large to include. `docs/METHODOLOGY.md` lists what it was built from.

## Rights

The English text belongs to the book's author, translators and publisher. Fonts are under the SIL Open Font License (`docs/licences/`). The Qur'an text is the Tanzil Uthmani text.
