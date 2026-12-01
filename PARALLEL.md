# Parallel run — HERMIT beside MONOCLE

Started: **2026-12-01** (first independent HERMIT pack, PROMPT v2.0 / hermit v0.1).

The spec retires MONOCLE only after HERMIT has published on its own for seven consecutive days. This file is the
clock, so the decision is not made from memory.

## Criteria for the seventh day

1. Seven consecutive days with a build recorded in `builds` (checked by `run.py --check`).
2. No `UNAVAILABLE` in CYCLE, STRUCTURE, DERIVS or MACRO on any of those days — the paid gaps in FLOWS are
   expected and do not count against it.
3. No rule-test failure in that window.
4. At least one day where a supplier failed and the pack still published with a correct label.

## Then

MONOCLE's repo and page are kept and marked frozen in its README. Packs keep their engine name so a paste is
never ambiguous.
