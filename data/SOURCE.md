# Data source

**DOLOMITES** (Malaviya et al., *Dolomites: Domain-Specific Long-Form Methodical Tasks*, TACL 2025), https://dolomites-benchmark.github.io/.
The data is licensed CC-BY 4.0 by its authors. The raw files are not redistributed here; `scripts/build_items.py` rebuilds every item from them.

Downloaded December 9, 2026 from `https://dolomites-benchmark.s3.us-west-2.amazonaws.com/` into `data/raw/` (git-ignored):

| File | SHA-256 |
|---|---|
| dolomites_tasks_anon.jsonl | 8e73f2a3a65faddbbe6beb867dd1b5f7566ebdbfdc7c0a4c3eb725b7c49dfffd |
| dolomites_examples.zip | 62ee47b4cdf67d1efd7a21029384a929e3d66cab49989aab85ea3534b8b86c32 |
| dolomites_examples.dev.public.jsonl (from the zip) | 5e46e49a38f66de35261a782ae368965a7b8716aa1ebb0b73d438f36cbf22ce4 |
| dolomites_examples.test.noreference.jsonl (from the zip) | bc3f8e7525062e58b144548de664bb0f3888109b7b97097531555636680d05fd |

Counts from `python scripts/build_items.py`:
- Examples read: 1,857 (820 dev, 1,037 test). The website lists 830 dev examples; the file holds 820.
- Eligible tasks: 156. Pilot: 10 tasks. Main: 146 tasks, one example each (62 dev, 84 test), giving 438 items.
