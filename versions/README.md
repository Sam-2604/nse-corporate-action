# Versions

These are the iterations the project went through, kept for reference. They are not for running - use `corporate_actions.py` in the repo root.

| File | Stage |
|---|---|
| `v1_exploration.py` | Confirming `NseUtility` works. Just commented examples; nothing saved. |
| `v2_single_type.py` | First CSV output. Single hardcoded category at a time. |
| `v3_categorized.py` | Friend-ready version with the full category dict. The current `corporate_actions.py` in the repo root is this cleaned up — argparse, validation, portable paths, better error handling. |

Between v2 and v3, `unique_subjects.py` (in the repo root) was run to discover every distinct `subject` value NSE uses, which is where the 17-category list comes from.
