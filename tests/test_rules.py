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


def test_provenance_tags_present():
    pack = ROOT / "pack.md"
    if not pack.exists():
        return
    body = pack.read_text(encoding="utf-8").split("---\n\n", 1)[-1]
    in_section, bullets = False, []
    for ln in body.splitlines():
        if re.match(r"^## \d ", ln):
            in_section = True
            continue
        if ln.startswith("## "):
            in_section = False
        if in_section and ln.startswith("- "):
            bullets.append(ln)
    untagged = [ln for ln in bullets if not ln.startswith("[")]
    assert not untagged, f"lines without a provenance tag: {untagged[:3]}"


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
