#!/usr/bin/env python3
"""HERMIT — collect, compute, compose, publish one pack.

    python run.py --once      one cycle: collect -> store -> pack.md + pack.json
    python run.py --check     statuses, store sizes, rule test; exit 1 on a failed rule
    python run.py --probe     delegate to probe.py

No dependency on any other repository we own. Every number in the pack is either stored here or
arithmetic on stored rows.
"""
import json
import os
import pathlib
import sys
import time
from datetime import datetime, timezone

import pack
import sources
import store

HERE = pathlib.Path(__file__).resolve().parent

# The one rule. If this string appears in the tree outside the docs, HERMIT has stopped being a hermit.
FORBIDDEN = "aikeluargalee-tech" + ".github" + ".io"   # assembled: the literal must not exist in the tree


def collect(con, progress=print):
    """Run every collector, keep the results, never abort the build on one failure."""
    extras = {}
    jobs = [
        ("1D", lambda: sources.klines_with_failover(con, "1Dutc", progress)),
        ("4H", lambda: sources.klines_with_failover(con, "4H", progress)),
        ("1H", lambda: sources.klines_with_failover(con, "1H", progress)),
        ("coinbase-spot", lambda: sources.coinbase_spot(con)),
        ("kraken-spot", lambda: sources.kraken_spot(con)),
        ("okx-derivs", lambda: sources.okx_funding_oi(con)),
        ("deribit-options", lambda: sources.deribit_options(con)),
        ("fred", lambda: sources.fred(con)),
        ("defillama", lambda: sources.defillama_stablecoins(con)),
        ("coinmetrics", lambda: sources.coinmetrics(con)),
    ]
    for name, fn in jobs:
        r = fn()
        extras[name] = {"ok": r.ok, "stamp": r.stamp, "rows": r.rows,
                        "note": r.note, "extra": r.extra}
        progress(f"  {'ok ' if r.ok else 'FAIL'} {name:16s} rows={r.rows:<5d} {r.note[:60]}")
    return extras


def run_once():
    con = store.connect()
    print("  collecting:")
    extras = collect(con)
    print("  composing pack:")
    md_body, meta = pack.build(con, extras, progress=lambda m: print(f"  {m}"))

    prompt = (HERE / "prompt.md").read_text(encoding="utf-8")
    built = pack.dual(pack.now_utc())
    prompt = prompt.replace("{BUILT}", built)
    md = prompt.strip() + "\n\n---\n\n" + md_body

    (HERE / "pack.md").write_text(md, encoding="utf-8")
    meta["built"] = built
    meta["prompt_version"] = prompt.splitlines()[0].split("·")[0].strip()
    (HERE / "pack.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    store.record_build(con, int(time.time()), "PARTIAL" if not meta["complete"] else "COMPLETE", len(md))
    con.close()

    print(f"\n  {meta['prompt_version']} · {meta['pack_version']} · as of {meta['as_of']}")
    print(f"  {'COMPLETE' if meta['complete'] else 'PARTIAL'} · {len(md):,} bytes · "
          f"store {sum(meta['store'].values()):,} rows")
    return 0


def rule_test():
    """Fail if HERMIT reaches back into our own published artifacts."""
    problems = []
    for p in HERE.rglob("*"):
        if p.is_dir() or p.suffix not in (".py", ".yml", ".yaml", ".html", ".json", ".md"):
            continue
        if p.name in ("SPEC.md", "SOURCES.md") or "pack.json" in p.name or p.name == "README.md":
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if FORBIDDEN in text:
            problems.append(str(p.relative_to(HERE)))
    return problems


def run_check():
    con = store.connect()
    print("  store:", store.counts(con))
    b = con.execute("SELECT ts,status,pack_bytes FROM builds ORDER BY ts DESC LIMIT 1").fetchone()
    if b:
        print(f"  last build: {pack.dual(ts=b[0])} · {b[1]} · {b[2]:,} bytes")
    else:
        print("  last build: none")
    days = con.execute("SELECT DISTINCT date(ts,'unixepoch') FROM builds ORDER BY 1 DESC LIMIT 14").fetchall()
    streak = 0
    for i, (d,) in enumerate(days):
        if i == 0 or (datetime.fromisoformat(days[i - 1][0]) - datetime.fromisoformat(d)).days == 1:
            streak += 1
        else:
            break
    print(f"  parallel run: {streak} consecutive day(s) published (need 7) · "
          f"latest {days[0][0] if days else 'none'}")

    probs = rule_test()
    if probs:
        print("  RULE VIOLATION — these files reference our own published artifacts:")
        for p in probs:
            print("   ", p)
        con.close()
        return 1
    print(f"  rule ok: no '{FORBIDDEN}' references in code")
    if not (HERE / "pack.md").exists():
        print("  pack.md missing — run --once")
        con.close()
        return 1
    con.close()
    return 0


def main():
    if "--probe" in sys.argv:
        import probe
        return probe.main()
    if "--check" in sys.argv:
        return run_check()
    if "--once" in sys.argv or len(sys.argv) == 1:
        return run_once()
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
