# Technical Notes

This file documents *why* the code is shaped the way it is. Read this before changing things - most of the design choices are deliberate trade-offs for a non-technical primary user.

## Stack and dependencies

- **Python 3.9+** - chosen for the user's existing setup; nothing here uses 3.10+ syntax.
- **pandas** - the upstream `NseUtility` returns DataFrames, so pandas is in the dependency graph whether we want it or not. We use it directly only for the `to_csv` call.
- **requests** - transitive via `NseUtility`.
- **No virtualenv tooling, no Poetry, no Docker.** The primary user runs the script from VS Code by clicking the Play button. Anything heavier was friction without payoff.

## Why `NseUtility` is an external dependency

`NseUtility.py` is a single-file library by FabTrader (an algo-trading blogger), shared via a blog post and accompanying YouTube tutorial. It wraps NSE's undocumented JSON endpoints with the cookie/header handshake NSE requires.

- **Blog post / download:** https://fabtrader.in/blog/a-python-utility-to-fetch-live-data-from-nse-india-website
- **YouTube tutorial:** https://www.youtube.com/watch?v=QavYQKFht_U

This repo does **not** include the file for two reasons:

1. **Attribution.** The library is FabTrader's work. Bundling it here without permission would blur the line between what we wrote and what we're using. The README tells users exactly where to get it; they download it directly from the original author.
2. **No redistribution right.** FabTrader publishes the file for educational and non-commercial use. The blog post does not grant redistribution rights. Keeping it out of this repo is the safe call.

**The trade-off:** one extra setup step. A user has to visit the blog link and download the file. For a single-user personal tool, that is fine. For a distributed tool, the right solution would be to contact FabTrader and ask about licensing terms.

**What this means for patching:** the bare `except:` clauses in NseUtility cannot be patched in a shared fork (there is no public repo to fork). Any local patches should be applied to the downloaded copy only, documented in a comment at the top of the file, and never redistributed.

## Why one big script, not a package

The script is ~170 lines including the docstring. Packaging it (`pyproject.toml`, modules, entry points) adds files but no capability. The mental cost of "where do I look for the date logic?" goes up. A flat script is fine at this size.

The two helper scripts (`unique_subjects.py` and the versioned files) are separate not for modularity but because they have different jobs and different run cadences.

## Why per-category CSVs *and* a combined one

The primary use case is a treasury/risk analyst opening one file in Excel and filtering it. Two reasons we still split:

1. **Workflow ergonomics.** "Open `Bonus.csv`" is faster than "open the combined file, filter the subject column for `contains('Bonus')`."
2. **Easy commenting out.** The dict-of-categories pattern lets a non-technical user disable categories they don't care about with `#`. That requires per-category outputs.

The combined file exists for anyone doing analysis in pandas/Excel who'd rather filter once.

## Why substring filtering, with known overlap

NSE's `subject` column is free-form English. Sample values:

- `"Dividend - Rs 5/- Per Share"`
- `"Interim Dividend - Rs 2.50/- Per Share"`
- `"Special Dividend Rs 10/- And Final Dividend Rs 5/-"`
- `"Buy Back"`
- `"Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 2/- Per Share"`

There is no clean enum. Any classifier we build has to deal with messy substring soup. We chose substring match because:

- **It's transparent.** A user reading the `ACTIONS` dict can predict what each CSV will contain.
- **It's how NseUtility's own filter already works.** Building a stricter layer on top would mean keeping two filter logics in sync.
- **Regex with word boundaries was considered and rejected.** Adding `\b` boundaries would break on things like `"Bonus issue 1:1"` (works) vs `"Bonus-Issue"` (breaks at the hyphen). Free-form text doesn't sit politely on word boundaries.

The cost is overlap: `Dividend.csv` is a superset of `Interim_Dividend.csv` and `Special_Dividend.csv`. The README states this. Downstream dedup is one line of pandas if a user needs it.

## Why hardcoded category names rather than auto-discovery

`unique_subjects.py` *could* be run on every invocation to discover categories on the fly. We don't, because:

1. Auto-discovery would produce hundreds of categories - every dividend has a unique amount string, so each row is its own "subject."
2. The point of the categories is *consolidation*, not exhaustive labelling.
3. Categories curated once and reviewed when NSE introduces new types is the right cadence.

The discovery script is provided so the curation step is reproducible, not automated away.

## Date handling

- Format is DD-MM-YYYY, matching NSE's API expectation. The script validates with `argparse` so you fail at parse time, not after the network call.
- Default window is the last 90 days. NSE rate-limits long windows; 90 days is roughly the boundary where single-shot queries are reliable.
- A from-date later than to-date exits with a clear message instead of silently returning empty.

## Error handling

Upstream `NseUtility.get_corporate_action` has a bare `except:` that returns `None` on any failure - network error, rate-limit, malformed JSON, anything. The wrapper here distinguishes three states:

| `_fetch` returns | Meaning |
|---|---|
| `>0` | Rows saved |
| `0` | API worked, returned empty (legitimately no actions in window) |
| `-1` | API call failed; CSV not written |

This is the minimum needed to debug a partial run. A proper fix would patch `NseUtility` to raise typed exceptions - but since there is no public repo to fork, that patch would need to be applied to a local copy only (and never redistributed without FabTrader's permission).

## What we did *not* do, and why

- **No database.** CSV is the deliverable; persistence is the user's OneDrive folder.
- **No caching.** NSE updates intra-day; cached responses would mislead a treasury workflow more than they'd save.
- **No scheduler / cron / Streamlit wrapper.** The user runs it manually a few times a week. Scaffolding for autonomy we don't need is scaffolding to maintain.
- **No CI.** It's a personal tool. The sample outputs in `sample_outputs/` serve as a smoke-test reference set.
- **No web service.** A hosted version would get blocked by NSE within hours - rate limits, IP bans, or a cease-and-desist for scraping. NSE publishes the same data on `nseindia.com/companies-listing/corporate-filings-actions` with a date filter and a download button, so a hosted wrapper around it adds nothing.

## What would change if this were going to production

In rough order of importance:

1. Contact FabTrader and clarify licensing terms so `NseUtility` can be included, patched, and redistributed properly. Patch the bare `except:` clauses to raise typed exceptions.
2. Add retries with exponential backoff for the NSE call (it transient-fails often).
3. Chunk multi-year windows into 90-day slices automatically.
4. Add a `--dedupe` flag that writes disjoint CSVs.
5. Write a thin parser for the `subject` column to extract amounts/ratios into separate columns (so `"Bonus 1:10"` becomes `bonus_num=1, bonus_den=10`).
6. Add tests against frozen JSON fixtures so behaviour is verifiable without hitting NSE.

---
<em>Samarth Goradia</em>