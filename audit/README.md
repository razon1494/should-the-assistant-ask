# Manual audit (PREREGISTRATION.md section 7)

1. Build the sheet: `python scripts/build_audit.py`. The output is deterministic (seed 20261209).
2. Open `audit/audit_sheet.html` in Chrome or Edge and label all 80 entries. Answers save in the browser as you go.
3. Click **Download labels**, then move `audit_labels.csv` into this folder.

`key_DO_NOT_OPEN.json` maps each audit id to its model, policy and condition. Do not open it until labeling is finished. The sheet and the key are not committed because they contain dataset text, and the script rebuilds them identically.

Choices made for the audit are logged in `../DEVIATIONS.md` (D1, D2).
