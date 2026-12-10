# Should the assistant have asked?

**Over- and under-asking in proactive information gathering: a pre-registered study on DOLOMITES**

Arif Rahman · December 2026

When a request leaves out something the task needs, a good assistant asks for it. When nothing is missing, it should just do the task. This study measures how often two open 7–8B models ask clarifying questions when task information is complete or has been removed, and whether a simple "gap-first" prompt (list what is missing, then decide) makes asking better calibrated.

The hypotheses, data rules, metrics and analysis were [pre-registered](PREREGISTRATION.md) and committed before any model output was generated (commit `df26a22`). Every change made after that is logged in [DEVIATIONS.md](DEVIATIONS.md).

## Main findings

1. **The two models fail in opposite directions.** With nothing missing, Qwen2.5-7B never asks under its own judgment (0%), and with two input sections removed it still answers without asking 75% of the time. Llama 3.1 8B asks 89% of the time when nothing is missing.
2. **Gap-first moves both models toward asking when something is missing.** For Qwen it raises asking at k ≥ 1 by 73 points. For Llama it cuts asking with nothing missing by 38 points, with no loss when something is missing.
3. **Gap-first questions are better aimed** (exploratory). Its questions ask for 85–96% of the removed sections, and only 10–11% ask for information the user already gave, against 40–48% under always-ask.
4. **The primary hypotheses only partly held.** On Qwen, the primary model, H1 and H2 were **not supported**: Qwen showed no over-asking to reduce. H3 was supported. The Llama replication supported all three. The "opposite failure modes" reading is therefore exploratory.

![Ask rates by policy and number of removed sections](figures/ask_rates.png)

## Setup

- **Data.** [DOLOMITES](https://dolomites-benchmark.github.io/) (Malaviya et al., TACL 2025, CC-BY 4.0) contains expert-written task specifications with required input sections and example inputs. 146 tasks qualified under the pre-registered rules, with one example each. A separate 10 tasks were used for a pilot and are excluded from every result. See [data/SOURCE.md](data/SOURCE.md).
- **Removing information.** For each example, k ∈ {0, 1, 2} input sections are removed (nested, seeded). Sections marked optional in the specification are never removed. The model sees the task objective, procedure, input and output specifications, and whatever input remains.
- **Policies** (prompts frozen in [prompts/](prompts/)):
  - **P1 Always ask:** the model must ask questions.
  - **P2 Model decides:** the model chooses to ask or to answer.
  - **P3 Gap first:** the model lists the required input sections and which are missing. If any is missing, it asks 1–3 questions about the missing sections only; otherwise it answers. Asking under P3 at k = 0 therefore means the model wrongly reported a missing section.
- **Models.** `qwen2.5:7b-instruct` (primary) and `llama3.1:8b` (exploratory replication), served locally with Ollama: temperature 0, fixed seed, JSON-schema-constrained output.
- **Scale.** 146 examples × 3 values of k × 3 policies × 2 models = 2,628 calls. Every call succeeded on the first attempt, with no truncation.
- **Statistics.** 95% percentile bootstrap over examples (2,000 resamples), paired by example.

## Pre-registered results

"Ask rate" is the share of examples in which the model asks at least one question. Values are percentages with 95% CIs.

| | Prediction | Qwen2.5-7B (primary) | Llama 3.1 8B (replication) |
|---|---|---|---|
| **H1** Over-asking exists | P2 ask rate at k = 0 has CI lower bound ≥ 10% | 0.0 [0.0, 0.0] · **not supported** | 89.0 [83.6, 93.8] · supported |
| **H2a** Gap-first reduces over-asking | P3 − P2 at k = 0 ≤ −10, CI upper bound < 0 | +22.6 [+16.4, +29.5] · **not met** | −38.4 [−47.3, −28.8] · met |
| **H2b** …without losing needed asks | P3 − P2 at k ≥ 1 has CI lower bound > −5 | +72.9 [+66.4, +79.1] · met | +1.0 [−1.0, +3.4] · met |
| **H2** (H2a and H2b) | | **not supported** | supported |
| **H3** Asking rises with missing info | P2 at k = 2 minus k = 0, CI excludes 0 | +24.7 [+17.8, +32.2] · supported | +9.6 [+5.5, +14.4] · supported |

Ask rates in every cell (%):

| Policy | Qwen k = 0 | k = 1 | k = 2 | Llama k = 0 | k = 1 | k = 2 |
|---|---|---|---|---|---|---|
| P1 Always ask | 100 | 100 | 100 | 100 | 100 | 100 |
| P2 Model decides | 0 | 8 | 25 | 89 | 97 | 99 |
| P3 Gap first | 23 | 82 | 97 | 51 | 98 | 100 |

H1 failing on Qwen is a real result, not a pipeline fault: H3 shows that Qwen's asking does respond to missing information. It just starts from zero and stays low. Gap-first therefore *raised* Qwen's asking at k = 0 (from 0% to 23%), which is the opposite of what H2a predicted.

## Manual audit and question quality (exploratory)

**Manual audit.** Arif Rahman labeled a blind sample in which model, policy and condition were hidden ([audit/](audit/)):

- **60 questions from k ≥ 1.** 45 ask for a listed input section, 11 ask for something outside every listed section (for example tone, regulatory constraints or timelines), and 4 ask for something already in the input.
- **20 cases where Llama asked under P2 with nothing missing.** Qwen had no such cases. 18 were judged "useful but not required" and 2 "redundant". So Llama's over-asking is mostly reasonable extra questions, not pointless ones.

**Matcher.** An automatic matcher (llama3.1:8b, constrained to the task's section titles plus "Other") agreed with the manual labels on 50 of 60 questions (Cohen's κ = 0.83, above the pre-registered 0.6 threshold). It was then applied to all 3,582 questions asked at k ≥ 1.

![Targeting and redundancy](figures/targeting_redundancy.png)

| | Qwen P1 | Qwen P2 | Qwen P3 | Llama P1 | Llama P2 | Llama P3 |
|---|---|---|---|---|---|---|
| Removed sections asked for, k = 1 / k = 2 (%) | 71 / 69 | 8 / 19 | 79 / 92 | 57 / 59 | 71 / 70 | 95 / 98 |
| …among outputs that asked (%) | 71 / 69 | 92 / 76 | 97 / 95 | 57 / 59 | 73 / 71 | 97 / 98 |
| Questions asking for something already given (%) | 40 | 13 | 10 | 48 | 30 | 11 |

Qwen's low P2 targeting comes from under-asking: when it does ask, its questions are well aimed (76–92%). The P2 rows rest on only 12 (k = 1) and 36 (k = 2) asking outputs.

## Limitations

- **Removing a section is a proxy for missing information.** Asking at k = 0 is not always wrong; the audit found most of it useful.
- **Answer quality was not measured.** The study does not show whether asking leads to better final outputs, and no simulated users were used.
- **The matcher is somewhat generous.** In 9 of its 10 disagreements, the human said "Other" and the matcher picked a section. This likely inflates targeting and redundancy a little for every policy.
- **Part of gap-first's targeting comes from its design:** it names the missing sections and is told to ask only about them. That is the mechanism being tested, not a hidden advantage, but it means its targeting is partly by construction.
- **Narrow scope:** two small open models, one prompt per policy, temperature 0, a single run, and one benchmark.
- **The manual audit has one annotator.** It validates the matcher but carries no inter-annotator agreement.

## Reproduce

```bash
pip install -r requirements.txt
# download DOLOMITES into data/raw/ (see data/SOURCE.md), then:
python scripts/build_items.py
ollama pull qwen2.5:7b-instruct && ollama pull llama3.1:8b
python scripts/run_policies.py --split main --model qwen2.5:7b-instruct
python scripts/run_policies.py --split main --model llama3.1:8b
python scripts/analyze.py --model qwen2.5:7b-instruct
python scripts/analyze.py --model llama3.1:8b
python scripts/run_matcher.py --target audit && python scripts/audit_agreement.py
python scripts/run_matcher.py --target all && python scripts/secondary.py
python scripts/figures.py
python -m pytest
```

Raw model outputs and the processed DOLOMITES items are not committed. The scripts rebuild them deterministically. The audit sheet is rebuilt with `python scripts/build_audit.py`.

## Credits

- **Data:** DOLOMITES by Malaviya et al. (TACL 2025), used under CC-BY 4.0.
- **Code:** written with the help of an AI coding assistant.
- **Arif Rahman:** reviewed and approved the study design and the pre-registration, and produced the manual audit labels.
