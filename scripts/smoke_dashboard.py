"""Render every dashboard page headlessly (Streamlit AppTest) and fail on any exception or error box.

    python scripts/smoke_dashboard.py            # all pages
    python scripts/smoke_dashboard.py --ask      # also asks the copilot each suggested question
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("ZIPPTO_FORCE_OFFLINE", "1")   # never call a paid API from a smoke test

from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(ROOT / "dashboard" / "app.py")


def _page_names() -> list[str]:
    import ast
    tree = ast.parse((ROOT / "dashboard" / "app.py").read_text(encoding="utf-8"))
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "PAGES" for t in n.targets):
            return [e.value for e in n.value.elts]
    raise RuntimeError("PAGES not found")


def check_page(page: str, ask: bool = False) -> list[str]:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    at.sidebar.radio[0].set_value(page).run()
    problems = [f"exception: {e.value}" for e in at.exception]
    problems += [f"error box: {e.value[:160]}" for e in at.error]
    if not at.title:
        problems.append("no title rendered")
    elif page != "CFO Control Tower" and at.title[0].value == "CFO Control Tower":
        problems.append("page did not switch (still on the landing page)")
    if ask and page.startswith("Ask"):
        for i, b in enumerate([b for b in at.button if b.key and b.key.startswith("s")]):
            b.click().run()
            problems += [f"ask[{i}] exception: {e.value}" for e in at.exception]
            problems += [f"ask[{i}] error: {e.value[:120]}" for e in at.error]
    return problems


if __name__ == "__main__":
    ask = "--ask" in sys.argv
    bad = 0
    for p in _page_names():
        t = time.time()
        pr = check_page(p, ask)
        bad += bool(pr)
        print(f"{'FAIL' if pr else 'ok  '} {p:34s} {time.time() - t:5.1f}s" + ("" if not pr else "\n      " + "\n      ".join(pr)))
    print(f"{bad} page(s) with problems")
    sys.exit(1 if bad else 0)
