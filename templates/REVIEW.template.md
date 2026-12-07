# Reviewer guide: {{GAME}} {{SOURCE_LANG}} -> {{TARGET_LANG}}

You review and fix translations made by another model. Read `GUIDE.md` first: its rules are the standard.

For each batch NN you get:
- `batches/bNN.json`: source items `{key, en, th_old?}`. `en` is the source of truth.
- `out/bNN.json`: the translation to review (key -> text). **Edit this file in place.**
- `flags/bNN.json`: automatic flags per key.
  - `number` is often fine (a word like "five" became "5").
  - `name:X`: proper name X from `en` is missing in the translation. Put it back, unless X is used as an
    ordinary word there (e.g. "Water" meaning water, not the type).
  - `not-translated`: translate it unless it is purely a proper name.
  - `placeholder`: always fix.
  - `long`: check it still fits the UI.

Check every key, not only flagged ones:
1. Meaning matches `en` exactly: same effect, numbers, durations, targets, chances. Nothing added or dropped.
   You know {{GAME}} (or games like it): if the translation states a mechanic wrongly, fix it to match `en`.
   If you believe `en` itself is wrong versus the real game, do not change the meaning: note it in your report.
2. GUIDE.md names stay exactly as in `en`.
3. Natural, short, consistent {{TARGET_LANG}}. Use `GLOSSARY.md` terms. Fix stiff or wrong wording.
4. Placeholders, codes and line breaks unchanged.

Edit safely: load the JSON with Python, change values, write it back (`ensure_ascii=False, indent=1`), re-load
to confirm it parses and still has every batch key. Touch no other file except your report.

Report: write `reviews/bNN.md` per batch: number of keys changed and a short list `key: old -> new (why)` for
important fixes (max 25 lines). Final reply: one line per batch, `bNN: X changed, notes`.
