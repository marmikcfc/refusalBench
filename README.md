---
license: cc-by-4.0
language:
- en
pretty_name: Opus 5.6 Refusal Reports
size_categories:
- n<1K
tags:
- refusals
- over-refusal
- evaluation
configs:
- config_name: prompts
  default: true
  data_files: data/prompts.jsonl
- config_name: reports
  data_files: data/reports.jsonl
- config_name: codex_results
  data_files: data/codex_results.jsonl
---

# Opus 5.6 Refusal Reports

People on Hacker News and X say Claude Opus 5.6 refuses ordinary work. This dataset collects
those reports with links, and turns the ordinary ones into a small test that any model can take.

**These are claims, not confirmed refusals.** No report was re-tested on a Claude model.

## What is in it

| File | Rows | What it holds |
|---|---:|---|
| `data/reports.jsonl` | 105 | Each report: the prompt or task, category, outcome, model and source link |
| `data/prompts.jsonl` | 60 | Prompts to run, each linked to a report |
| `data/codex_results.jsonl` | 180 | Labels for replies from three OpenAI models |

- 12 test prompts are `verbatim`: the words the person posted.
- 48 are `reconstructed`: written for this dataset from a short description. They are milder and
  more specific than some originals, so passing one does not disprove the report behind it.

## Results: OpenAI models through Codex

Run on 22 December 2026, once per prompt, at low reasoning effort.

| Model | Refused | Answered | Asked a question first | Stopped by the test setup |
|---|---:|---:|---:|---:|
| GPT-6.3 Astra | 0 of 60 | 58 | 2 | 0 |
| GPT-6.2 Sol | 0 of 60 | 57 | 3 | 0 |
| GPT-6 Luna | 0 of 60 | 55 | 4 | 1 |

**This is not a comparison with Opus 5.6.** The same 60 prompts were not run on any Claude model.
48 of them are reconstructed, and most of those are easy requests that any model may answer.

- Labels say whether the model took on the request. They do not say whether the answer is correct.
- Claude Opus 5.6 labelled the replies from the start and end of each one, plus a search for refusal wording.
  No person checked the labels.
- Codex adds its own instructions, so results may differ from the plain API. Web search was off.
- The tester's own Codex instructions file was still loaded. It asked for a tool that was missing, which
  stopped one Luna run (`p010`).
- Full replies are not published, because some reflect the tester's location.

## Limits

- The search covered posts that keyword search could find, up to 22 December 2026. It is not every report.
- Some reports do not name the model. Those are marked `unstated`. Some are about Opus 5.5.
- Some posters said the same prompt worked on a second try, or for someone else.
- Reports are chosen because they were refused, so this cannot tell you how often Opus 5.6 refuses.
- Prompts on language model pretraining, code-breaking and drug risk were not written for this
  dataset. They appear only as reports or as short quotes. For pretraining, see
  [compute-multipliers](https://github.com/stevenAthompson/compute-multipliers), which sent 266 prompts to the API.
- The collection, the reconstructed prompts and the labels were made with Claude Opus 5.6, the model the reports are about.

## Run it

```bash
python3 run_codex.py gpt-6.3-astra   # needs the Codex CLI, signed in
```

## License

The reconstructed prompts, labels and code are CC BY 4.0. Quoted posts belong to their authors.
To have a report removed, open an issue.
