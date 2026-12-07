# game-translate-crew

An agent skill for translating games and mods with a crew of AI agents:

- **Translators**: cheap, fast agents (6-10 in parallel) each take one batch.
- **Reviewers**: stronger agents check every key against the source and the game's mechanics, fix the files,
  and write a short report.
- **Checks**: placeholders, numbers, proper names, untranslated text, overlong lines.
- **Normalization**: one term per concept across all batches.
- **Live dashboard**: progress per batch, auto-check results, sample lines. It can be opened from your phone
  on the same Wi-Fi.
- **Merge**: writes the result back in the original format.

Formats: JSON (flat or nested), `.lang` / `.properties`, CSV / TSV, YAML, `.po`.

It was first used on the Cobblemon Minecraft mod: about 6,300 strings, English to Thai, finished in about 1.5 hours.

## Install

Claude Code:
```
git clone https://github.com/fufu4826/game-translate-crew ~/.claude/skills/game-translate-crew
```
Antigravity (agy) / Gemini CLI:
```
git clone https://github.com/fufu4826/game-translate-crew ~/.gemini/skills/game-translate-crew
```
Recommended companion skill for translators: `humanizer`.

## Use

Ask your agent, for example: "translate this mod's `en_us.json` to Thai with the translate crew". The skill tells
it to:
1. Agree on the details with you first.
2. Split the work into batches.
3. Write the translator and reviewer guides.
4. Start the dashboard.
5. Run translators in waves.
6. Validate, then run the reviewers.
7. Normalize terms.
8. Merge back.

See [SKILL.md](SKILL.md).

Scripts (`scripts/`), all plain Python 3.9+ (PyYAML only for YAML):

| script | what it does |
|---|---|
| `make_batches.py` | source (+ old translation) -> `batches/bNN.json`, `proper_names.txt` |
| `validate.py` | flags per key -> `flags/bNN.json` |
| `normalize.py` | apply term rules (`rules.json`) to all outputs, with dry run and backup |
| `merge.py` | outputs -> target file in any supported format, optional name map |
| `dashboard.py` + `dashboard.html` | live progress page (`--host 0.0.0.0` for LAN) |
| `runstate.py` | record batch states and notes for the dashboard |
| `lang_io.py` | read/write all formats as a flat `{key: text}` dict |

## License

MIT
