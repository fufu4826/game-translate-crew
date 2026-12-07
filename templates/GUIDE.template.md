# {{GAME}} translation guide: {{SOURCE_LANG}} -> {{TARGET_LANG}}

You translate one batch of {{GAME}} text from {{SOURCE_LANG}} into {{TARGET_LANG}}.
Players: {{AUDIENCE}}. The text shows in {{WHERE}} (menus, tooltips, dialogue, logs).

## Files

- Input: `batches/bNN.json`, a list of `{"key", "en", "th_old"?}`. `en` is the source text (whatever the
  source language) and the source of truth. `th_old` is an older translation: a starting point only; fix it if
  it is wrong, stiff, or does not match `en`.
- Output: write `out/bNN.json` (same NN) as one JSON object `{ "<key>": "<translation>", ... }` with **every**
  key of the batch, valid UTF-8 JSON, nothing else. Do not edit any other file.
- `proper_names.txt`: names that must stay exactly as in `en`.
- `GLOSSARY.md` (if present): fixed terms. Always use them.

## Hard rules (checked automatically)

1. Keep every placeholder exactly, the same number of times: `%s`, `%d`, `%1$s`, `%%`, `{0}`, `{name}`,
   colour/format codes (`§a`, `<b>`, `[color]`), `\n`. You may reorder numbered placeholders.
2. Keep every number and percentage exactly. Use Arabic digits.
3. Keep in {{SOURCE_LANG}}, spelled exactly as in `en`: {{KEEP_NAMES}}.
   {{NAME_EXAMPLES}}
4. Same meaning as `en`: add nothing, drop nothing. Game rules and numbers must stay exact.
5. Short UI labels and buttons stay short: they sit in small boxes.

## Style

- {{STYLE}}
- Use the `humanizer` skill's ideas: no stiff word-for-word phrasing, no filler, no inflated words.
  Keep the tone of the source (plain for rules, flavour for lore).
- {{EXTRA_STYLE}}

## Reply

When the file is written, re-load it to confirm it parses and has every key, then reply in at most 5 lines:
how many keys you wrote and any keys you were unsure about.
