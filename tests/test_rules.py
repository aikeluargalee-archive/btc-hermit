"""Rules that keep HERMIT honest. Each test fails the build rather than warning.

    python -m pytest tests/ -q     (or: python tests/test_rules.py)
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FORBIDDEN = "aikeluargalee-tech" + ".github" + ".io"


def code_files():
    """Docs may mention the rule; code may not contain the forbidden host."""
    for p in ROOT.rglob("*"):
        if p.is_dir() or p.suffix not in (".py", ".yml", ".yaml", ".html"):
            continue
        if "__pycache__" in str(p):
            continue
        yield p


def test_no_own_artifacts():
    bad = []
    for p in code_files():
        text = p.read_text(encoding="utf-8", errors="ignore")
        if FORBIDDEN in text:
            bad.append(str(p.relative_to(ROOT)))
    assert not bad, f"HERMIT reaches back into our own published artifacts: {bad}"


def test_every_unavailable_has_a_reason():
    """An UNAVAILABLE with no reason is a shrug, which is not allowed."""
    pack = ROOT / "pack.md"
    if not pack.exists():
        return
    text = pack.read_text(encoding="utf-8")
    for line in text.splitlines():
        if "UNAVAILABLE" in line:
            assert "—" in line or "-" in line.split("UNAVAILABLE", 1)[1], f"no reason given: {line[:90]}"


def test_insufficient_history_states_counts():
    pack = ROOT / "pack.md"
    if not pack.exists():
        return
    for line in pack.read_text(encoding="utf-8").splitlines():
        if "INSUFFICIENT HISTORY" in line:
            assert re.search(r"\d+\s*(samples|days|rows)", line), f"no count given: {line[:90]}"


def test_no_judgement_words():
    """The data section must not contain an opinion."""
    pack = ROOT / "pack.md"
    if not pack.exists():
        return
    body = pack.read_text(encoding="utf-8").split("---\n\n", 1)[-1]
    banned = ("bullish", "bearish", "cheap", "expensive", "overbought", "oversold",
              "likely", "suggests", "we expect", "should buy", "should sell")
    hits = [ln for ln in body.splitlines() if any(w in ln.lower() for w in banned)]
    assert not hits, f"judgement words in the data section: {hits[:3]}"



def test_pack_deterministic():
    """Same store, same extras -> byte-identical body. If this fails, the pack is not reproducible."""
    import store as _store
    import pack as _pack
    con = _store.connect(str(ROOT / "hermit.db"))
    md1, _ = _pack.build(con, {})
    md2, _ = _pack.build(con, {})
    con.close()
    assert md1 == md2, "pack body differs between two identical builds"


def test_no_future_stamps():
    """A stamp ahead of now means we recorded a settlement time instead of an observation."""
    import json
    import time as _t
    p = ROOT / "pack.json"
    if not p.exists():
        return
    meta = json.loads(p.read_text())
    now = _t.time() + 300
    bad = [(s["id"], s["stamp"]) for s in meta["sections"] if s.get("stamp") and s["stamp"] > now]
    assert not bad, f"stamps in the future: {bad}"


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  PASS {name}")
            except AssertionError as e:
                failures += 1
                print(f"  FAIL {name}: {e}")
    print(f"\n  {failures} failure(s)")
    sys.exit(1 if failures else 0)
