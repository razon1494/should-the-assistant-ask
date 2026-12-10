# Deviations from the pre-registration

Changes made after registration (December 9, 2026). Each entry gives the date, what changed, and why. The registered document is not edited.

## D1. Part B of the manual audit comes from Llama only (Dec 9, after the main run)

**Registered:** "20 asking cases at k = 0 under P2" (section 7). The model is not named.

**What happened:** Qwen2.5-7B (primary) asked in 0 of 146 P2 cases at k = 0, so there is nothing to sample from it. All 20 cases are drawn from Llama 3.1 8B, which asked in 130 of 146 cases. Same seed and sampling rule as registered. This part is descriptive only and does not enter H1 to H3.

## D2. Part A pools both models; the manual label is recorded as two fields (Dec 9, before any labeling)

**Registered:** "60 questions sampled at random (seed 20261209) from P1 to P3 at k ≥ 1, each labeled with the section it targets, 'other', or 'already provided'". The model is not named.

**What we did:** the 60 questions are sampled uniformly from all questions both models asked at k ≥ 1, because the matcher will be applied to both. The sample has 28 Qwen and 32 Llama questions. The label is recorded as `target` (a section title or "Other") plus `already_provided` (yes/no). The registered three-way label is recovered as: "already provided" if `already_provided` is yes, otherwise `target`. Cohen's kappa for the matcher is computed on `target`, which uses the same label set as the matcher.
