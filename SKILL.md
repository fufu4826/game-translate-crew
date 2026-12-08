---
name: game-translate-crew
description: |
  Translate a game or mod's language files with a crew of cheap translator agents working in parallel, stronger
  reviewer agents checking every batch against the source and game mechanics, automatic checks, one-term
  normalization, a live progress dashboard, and a merge back to the original file format.
  Use when the user wants a game, mod, plugin or app UI localized (e.g. "translate this mod to Thai",
  "แปลเกมนี้เป็นไทย", "fill the missing translations", "polish the existing translation"), for JSON, .lang,
  .properties, CSV/TSV, YAML or .po files.
license: MIT
metadata:
  version: "1.0.0"
---

# Game translate crew

A pipeline proven on a 6,300-string Minecraft mod (Cobblemon, English -> Thai): translators in waves of 6-10,
8 reviewers, then automatic checks, about 1.5 hours end to end. You (the orchestrator) plan, launch, watch,
check and merge. You do not translate thousands of strings yourself.

Scripts are in `scripts/` next to this file; templates in `templates/`. Python 3.9+; PyYAML only for YAML.

## 0. Agree on the details first (one question at a time)

Ask the user, one question per message, only what you cannot see in the files:
1. Source file(s) and target language; is there an older translation to polish (gives `th_old`)?
2. Scope: fill missing only, polish existing, or both.
3. Names policy: which names stay in the source language (characters, items, skills, places, stats...).
   Any special rule (e.g. "Pokémon names as Japanese romaji")? Then a name map for `merge.py --name-map`.
4. Translators and reviewers to use, and how many at once (see 3 and 5 below). The owner may want a live
   dashboard on the LAN.

## 1. Make the work folder and batches

```
python scripts/make_batches.py --source <src file> --work <WORK> [--old <old translation>]
       --exclude "<regex of keys to skip>" --names-from "<regex of keys whose values are names>"
       [--names-file extra_names.txt] [--budget 26000]
```
- Exclude keys whose value must stay in the source language (pure name keys), so nobody wastes time on them.
- `--names-from` collects proper names (e.g. `^item\.[a-z_]+$`, `\.name$`) into `proper_names.txt`.
- Budget ~26k characters per batch suits a fast model; small strings may give 500-1000 keys per batch.

## 2. Write GUIDE.md, REVIEW.md, GLOSSARY.md in WORK

Copy `templates/GUIDE.template.md` and `templates/REVIEW.template.md` into WORK as `GUIDE.md` and `REVIEW.md`
and fill every `{{...}}`: game, languages, audience, which names stay, 2-3 examples of correct output, style
words players actually use. Put fixed terms in `GLOSSARY.md` (term -> translation). Translators read these;
the prompt to each agent stays one line.

Install the `humanizer` skill for the translator tool if it is not there (agy: `~/.gemini/skills/humanizer`).

## 3. Start the dashboard (optional, the owner likes it)

```
python scripts/dashboard.py <WORK> --title "<Game> -> <Lang>" --port 8790 [--host 0.0.0.0]
```
Prefer the app's preview/launch tooling to run it (e.g. a `.claude/launch.json` entry with env `HOST`, `PORT`).
`--host 0.0.0.0` lets phones on the same Wi-Fi open `http://<LAN-IP>:8790`; say so and give the LAN IP.
Update states as you go: `python scripts/runstate.py <WORK> running H b07 b08 ...`
(`review`, `done` with `NOTE="..."` for reviewer notes).

## 4. Translate in waves

One-line prompt per batch, run 6-10 in parallel (one message, many tool calls):

> Read GUIDE.md in this folder and follow it exactly. Your batch is batches/b07.json; write out/b07.json.
> Use the humanizer skill for natural <language>.

- With the `lc-agents` MCP: `run_agy`, `model: hydrogen`, `mode: accept-edits`, `effort: medium`,
  `cwd: <WORK>`, `timeout_sec: 1800`. Any other delegate that can read/write files works (Codex, a cheap
  subagent model).
- Codex: use `gpt-6.1-terra` (effort medium, sandbox workspace-write) with small batches (`--budget 4000`,
  ~80-180 short lines) and a self-check step in the prompt ("run `python check.py bNN` and fix until 0
  problems"; a tiny per-batch checker in WORK). `gpt-6-luna` is not for translation: on ~300-line batches it
  skipped 4 of 7 and filled 3 with a few repeated template lines and wrong names.
- Run `validate.py` right after every wave, before any review: a batch marked REJECT (low variety / copied
  lines) goes back to a translator, never to a reviewer.
- Mark the wave `running` before, `review` after. When fewer batches remain than agents, re-split the rest
  so every agent gets a share.
- If the user stops a call mid-run, check `out/bNN.json` key counts before re-running anything.

## 5. Check and review

1. `python scripts/validate.py <WORK> --script <thai|cjk|hangul|cyrillic|arabic|latin|any>` writes
   `flags/bNN.json`. Look at a few flags of each kind yourself to learn which are false positives.
   It also guards against junk: `dup` (same text as a line with different source), `extra-name` (a name the
   source line does not have), and batch REJECT when distinct translations / distinct sources falls under
   `--min-variety` (0.85) or junk keys pass `--max-junk` (10%); exit code 2 then. Re-translate those batches.
2. Launch reviewers on all batches at once, grouped so each gets similar work (~600-900 keys), with a stronger
   model than the translators (e.g. Agent subagents with `model: sonnet`; `opus` for the hardest text):
   > Working folder: <WORK>. Read GUIDE.md and REVIEW.md there and follow REVIEW.md exactly. Your batches:
   > b01, b02, b03. Review every key, fix out/bNN.json in place, write reviews/bNN.md, reply one line per batch.
3. Review one batch yourself completely and spot-read ~30 random keys across all batches (source vs result).
   Check reviewer claims before trusting them: a reviewer may say the source is "wrong" when it is right.

## 6. One term per concept

Reviewers pick different words for the same thing. Count candidates across `out/` (a quick Python count),
choose the majority or the owner's preference, write `rules.json`, then:
```
python scripts/normalize.py <WORK> rules.json --dry   # preview
python scripts/normalize.py <WORK> rules.json         # apply (backs up out/ first)
python scripts/validate.py <WORK> --script <...>      # re-check
```

## 7. Merge back

```
python scripts/merge.py <WORK> --out <target file> [--base <old translation or source>] [--template <layout file>]
       [--name-map names.json]
```
The output format follows the `--out` extension; nested JSON/YAML, `.lang` comments and CSV columns are kept
from the template. Keys not translated keep the base value. `--name-map` swaps names inside translated text
(e.g. English -> local official names).

## 8. Ship and report

Install the result the way the game expects (mod resource pack, `lang/` folder, Steam workshop file...), then
tell the user: keys translated, reviewer fixes, normalization, what is still in the source language and why,
and what has not been seen in-game yet (line length, fonts). Keep the WORK folder: re-running a later game
version only needs new or changed keys (`make_batches.py --old <your merged file>`).

## Lessons from the first run

- Hard rules (placeholders, numbers, names) go in the guide and in `validate.py`; style goes in the guide.
- "number" flags are mostly words turned into digits; "name" flags are often the name used as a plain word.
- A 1-line prompt + files beats long prompts: the agents re-read GUIDE.md themselves.
- Translators sometimes keep `th_old` mistakes (old text from another game version): the guide must say
  `en` wins.
- Fonts and line wrapping are a separate problem (e.g. Thai in Minecraft needs a font pack and its UI only
  wraps at spaces); check the real game before calling it done.
- Second run (10,600 strings from 32 mods, mostly NPC dialogue): put the speaker in the key and tell the guide
  how each kind of character talks (pronouns, polite endings); reviewers then check one voice per speaker.
- Some mods already ship your target language but players run the game in English: copy those files into
  your override instead of translating again.
- Look at what "untranslated" keys really are before launching agents: most were names and stat
  abbreviations that the names policy keeps in the source language.
