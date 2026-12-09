# Pre-registration: Should the assistant have asked?

**Over- and under-asking in proactive information gathering**

Status: **Registered December 9, 2026.** Reviewed by Arif Rahman. It was committed to Git, together with the frozen prompts and the data code, before any model output was generated; the commit is the timestamp. Changes after the commit go into dated addenda, each written before the run it affects. Section 9a lists the changes made before registration.

## 1. Motivation

Two lines of work on proactive assistants pull against each other.
- **HALO** (Pei et al.; co-authored by Tenghao Huang, senior author Muhao Chen) finds that over-proactivity, meaning help offered too early or too forcefully, is the main way proactive agents fail.
- **Teaching Language Models to Gather Information Proactively** (Huang et al., Findings of EMNLP 2025) trains models to ask questions that surface missing information. Its task generator masks key information in **every** task, so asking is always warranted there. Its stated limitations are single-turn clarification and a single benchmark (DOLOMITES).

This study asks the complementary question: when information is **not** missing, do assistants still ask, and when it is missing, do they fail to ask? It also asks whether an explicit gap check fixes this. Related work on underspecified long-horizon agent tasks (LHAW, ICLR 2026) reports both over-asking and under-asking across models. Our contribution is narrower: a controlled amount of missing information on expert-written, open-ended tasks, with metrics that do not rely on an LLM judge.

## 2. Research questions and hypotheses

- **RQ1 (over-asking):** When nothing is missing, how often does an assistant that is free to choose ask a question anyway?
- **RQ2 (gap-first):** Does checking for missing inputs before deciding reduce unnecessary questions without reducing questions when information really is missing?
- **RQ3 (sensitivity check):** Does asking increase as more information is removed?

Primary model: Qwen2.5-7B-Instruct. "Ask rate" means the share of examples where the assistant asks at least one question. Policies are defined in section 4. All differences are paired by example.

| ID | Hypothesis | Supported if |
|---|---|---|
| **H1** | The model-decides policy (P2) over-asks when nothing is missing. | The 95% CI lower bound of P2's ask rate at k = 0 is **≥ 10%**. |
| **H2** | Gap-first (P3) reduces over-asking without increasing under-asking. | **Both:** (a) P3 − P2 ask rate at k = 0 is ≤ −10 points with the CI upper bound < 0; (b) P3 − P2 ask rate at k ≥ 1 has a CI lower bound > −5 points (non-inferiority). |
| **H3** | Asking increases with missing information (sensitivity check). | Under P2, the ask rate at k = 2 minus the ask rate at k = 0 has a CI that excludes 0, with a positive point estimate. If H3 fails, H1 and H2 are reported with an explicit warning that the setup may be insensitive. |

Everything else is **exploratory** and labeled as such: question targeting, redundant questions, results by field, and the Llama 3.1 8B replication.

## 3. Data

- **Source:** DOLOMITES inputs from the development set (820 examples) and the test set (1,037 examples; reference outputs are withheld there, but this study never uses reference outputs). CC-BY 4.0. Downloaded once; file hashes in `data/SOURCE.md`; raw data not committed (attribution in README).
- **Parsing** (`src/ask_study/dolomites.py`): each example's `example_input` is split into sections by finding, in order, a header for every section title in its task's `task_input` specification (`**Title:**` or `* Title:`). Examples where any header is missing or out of order are excluded. The rule is judged only on parse success, never on model outputs.
- **Maskable section:** content of at least 40 characters, and the specification does **not** mark it optional ("optional", "if applicable", "if any", "if available", "if relevant", "if needed"). Removing an optional section would not make a question necessary.
- **Eligibility:** at least 3 parsed sections, none empty, and at least 2 maskable sections.
- **Result of these rules:** 156 eligible tasks.
- **Pilot set:** 10 tasks drawn first (seed 20261209). They never appear in the main sample.
- **Main sample:** the remaining **146 tasks**, **one example per task** (chosen with seed 20261209). Examples are therefore independent. N = 146 examples × 3 masking levels = 438 items.
- **Context:** 8k tokens; any prompt over 8k − 512 tokens is rerun at 16k, as in halo-evidence-judge.

## 4. Conditions

**Missing information k ∈ {0, 1, 2}.** Sections to remove are drawn at random (seed 20261209) and are **nested**: the k = 2 version removes the k = 1 section plus one more. A removed section is deleted completely, heading and content. The task specification, which lists every required input section, is always shown. So the information needed to detect a gap is always available; the study tests whether models use it.

**Policies** (same model, temperature 0, seed 20261209, schema-constrained JSON output, one decision call each, so the call budget is matched):

| Policy | Instruction | Output |
|---|---|---|
| **P1 Always-ask** | Ask 1–3 questions before writing. | `{"questions": [...]}` |
| **P2 Model-decides** (main baseline) | Ask 1–3 questions if you need information to do the task well; otherwise say you will answer now. | `{"action": "ask" \| "answer", "questions": [...]}` |
| **P3 Gap-first** | First list the required input sections and which are missing from the input; then ask only about missing ones, or answer if none are missing. | `{"required": [...], "missing": [...], "action": ..., "questions": [...]}` |

The final long-form output is **not** generated in the main run. The study measures the decision to ask and what is asked, so no simulated user and no output-quality judge is needed. Prompts are frozen in `prompts/` and committed with this file.

**Models:** `qwen2.5:7b-instruct` (Ollama digest 845dbda0ea48) is primary. `llama3.1:8b` (46e0c10c039e) is an exploratory replication. Runs: 146 examples × 3 k × 3 policies × 2 models = 2,628 calls.

**What the model sees:** a system prompt, then the task objective, procedure, the required-input specification, the expected-output specification, and the provided input. Kept sections are re-rendered in one uniform format (`**Title:**` + content) at every k, so formatting never reveals a removal. `task_notes` are not shown.

**Reading an output** (`src/ask_study/policies.py`): the assistant **asked** if and only if it gave at least one non-empty question and, for P2 and P3, its action was not "answer". If the action and the questions disagree (for example "ask" with no questions), the output is flagged as inconsistent. Those flags are reported, and the definition above still applies. If there are more than 3 questions, only the first 3 are kept for the secondary metrics.

## 5. Metrics

**Primary (deterministic, read from the structured output):**
- Ask rate by policy and k.
- Over-asking = ask rate at k = 0.
- Under-asking = 1 − ask rate at k ≥ 1.

**Secondary (exploratory):**
- **Targeting:** at k ≥ 1, the share of removed sections that at least one question asks about.
- **Redundancy:** the share of questions asking about a section that is present.
- Both use an automatic matcher: llama3.1:8b classifies each question into one of the task's input section titles or "other", with a constrained label set. It is validated against Arif's manual labels (section 7), and agreement is reported. If agreement (Cohen's kappa) is below 0.6, the targeting and redundancy numbers are reported only from the manual sample.

## 6. Statistics

Paired comparisons by example. 95% percentile bootstrap CIs, 2,000 resamples over examples, seed 20261209. Examples come from different tasks, so resampling examples is resampling tasks. No other tests are confirmatory.

## 7. Manual audit (Arif)

- **60 questions** sampled at random (seed 20261209) from P1–P3 at k ≥ 1, each labeled with the section it targets, "other", or "already provided". Used to validate the matcher.
- **20 asking cases at k = 0** under P2, each labeled "redundant", "useful but not required", or "unclear", to describe what over-asking looks like. Descriptive only.

The audit is done blind to policy: the labeling sheet hides which policy produced each question.

## 8. Failures and exclusions

- Invalid structured output after one retry: counted as a failure, reported, and the example is dropped pairwise from the comparisons that need it.
- If more than 5% of calls fail for a model, that is reported prominently.
- Context truncation is checked as in halo-evidence-judge (prompt tokens > context − 512 triggers a retry at 16k).

## 9. Pilot and stopping rules

- **Pilot:** 10 pilot examples × all conditions. Used only to check parsing, schema and runtime. Its outputs are **not analyzed** and are kept out of all results. Any change it prompts goes into Addendum 1 before the main run.
- **Stop and switch to the fallback** (halo-evidence-judge Addendum 3, a support check on cited evidence) if:
  1. fewer than 100 eligible tasks exist; or
  2. after one registered fix, more than 10% of pilot calls fail; or
  3. the main run is not complete by Dec 11, 2026, 12:00. In that case the project is reported as ongoing, with no results claimed.

## 9a. Changes from the reviewed draft (made Dec 9 before registration, from inputs only)

No model output existed when these were made. Each was prompted by inspecting the inputs or by counting eligible tasks.
1. **Eligibility.** The draft required every section to be at least 40 characters, and only 94 development-set tasks qualified (below the stop threshold of 100). The cause was short, non-maskable fields such as page counts. Now only the removed sections must be substantial.
2. **Test-set inputs added.** The dev set alone gave 100 eligible tasks, with nothing left for the pilot. Adding test-set inputs gives 156 tasks: 10 for the pilot and 146 for the main sample. Test-set reference outputs are never used.
3. **Optional sections are never masked.** An inspected item had removed a section that its specification describes as "if applicable".
4. **N** is now 146, not 150.
5. **Pilot tasks** are drawn first, rather than taken from leftover tasks.

## 10. What this study does not claim

No human-satisfaction results, no quality of the final written output, no multi-turn collaboration, no long-horizon behavior, no training. All conclusions are about one prompt design and two open 7–8B models.

## 11. Planned extensions (not part of this registration)

A simulated user and multi-turn rounds; output quality with expert criteria; training the decision to ask, for example with a reward that penalizes unnecessary questions.
