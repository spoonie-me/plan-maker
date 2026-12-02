# Plan Maker

Draft a rehabilitation plan or a lesson plan on your own machine. A local model chooses. Code checks and writes.

- **Rehab:** the model reads a made-up case (diagnosis codes, weeks available) and picks exercise ids and phase lengths. Code checks them against fixed rules for those codes and writes a clinician page and a patient page. No model-written sentence reaches either page.
- **Lesson:** the model drafts a lesson for a teacher. Code checks the minutes add up and the structure holds, and labels the page as a draft. The lesson content is model text, and the page says so.

## What the code enforces (rehab)

- ME/CFS (G93.32): breathing and relaxation only, one phase, no scheduled increase. Graded exercise is not used.
- POTS (G90.A) and post-COVID (U09.9): the first phase is lying or seated only.
- Exercises must come from a fixed library and fit the body area. Unknown ids are rejected.
- Several codes together: the strictest rule wins.
- Codes missing from the table are listed as not covered. If none match, no plan is written.
- Case files must say `Synthetic: yes`, or the tool refuses them.

## Install (Portable Computer, local stdio MCP)

> Status, 2 December 2026: tests pass on the author's Mac. NOT yet run in Portable Computer or on a Dell. The steps follow the other entries in this slate.

1. In Portable Computer pick a local model (PPLX 27B or Qwen 27B) under Local.
2. Install Python 3. No packages needed.
3. Get this repo and run the tests:

```bash
python3 -m unittest discover -s tests
```

4. Settings > MCP servers > Add server > Local (stdio). Name: `plan-maker`. Command: the full path to Python. Argument: the full path to `server.py`.
5. If your app has a Skills page, upload `skill/plan-maker/SKILL.md`. Without it, paste the prompts below.

## Run

Rehab: `Use only the Plan Maker tools. Make a plan for the case knee-pots.txt. Report what the tool returns.`
Expected: a rejected first try is normal if the model puts an upright exercise in phase 1. Pages go to `demo/out/`.

Lesson: `Use only the Plan Maker tools. Draft a 45 minute Grade 7 science lesson on photosynthesis for a mixed-ability class.`

Demo cases in `demo/cases/` are made up. To use your own folder set `PLAN_MAKER_DIR` to its full path, with a `cases` folder inside.

## What leaves the machine

Nothing from this tool: it makes no network calls. It does not control what Portable Computer itself sends.

## Limits

- **The exercise library and the code table are a starter written by a non-clinician. No clinician has reviewed them.** Do not use for real care before one has.
- Doses are generic starting wording. The plan is a draft for a qualified person, not advice.
- 13 conditions and 22 exercises. Many real cases will have codes outside the table.
- The model can choose a poor sequence that still passes the rules. The checks stop unsafe choices the rules know about, not every unsafe choice.
- Lesson content is not fact-checked.
- Real patient data is refused unless the person running it sets `PLAN_MAKER_ALLOW_REAL=1`. This is a guard, not a compliance claim.

Local MCP servers run outside Portable Computer's sandbox. This one only reads `.txt` and `.md` files inside `cases/` and writes only to `out/`.

Built with AI coding help. Apache 2.0.
