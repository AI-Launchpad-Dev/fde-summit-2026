"""Export the slide deck (deck/project/) to a PDF backup, with clickable links.

The live deck is a Claude Slides artifact; deck/project/ is its source. This script renders
that source with headless Chrome so the repo always carries an offline copy:

    uv run --with playwright python scripts/export_deck_pdf.py            # writes deck/Evidence-Before-Autonomy.pdf
    uv run --with playwright python scripts/export_deck_pdf.py --check    # also reports slides whose content overflows

Needs Google Chrome (or `playwright install chromium`). Fonts load from Google Fonts; pass
--fonts-dir to use local @fontsource woff2 files instead (offline machines).
The rendering is close to, not identical with, the Slides viewer: for pixel-perfect output,
export from the Slides app itself (Share > Export > PDF).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "deck"
PROJECT = DECK / "project"

EXTRA_CSS = """
@page { size: 1920px 1080px; margin: 0; }
html, body { margin: 0; padding: 0; background: #FFFFFF; }
body { counter-reset: page; }
section { width: 1920px; height: 1080px; box-sizing: border-box; position: relative; overflow: hidden;
          page-break-after: always; break-after: page; }
section aside { display: none !important; }
.fragment { opacity: 1 !important; }
.rise, * { animation: none !important; transition: none !important; }
x-shape { display: block; }
x-shape[kind="arrow-right"] { clip-path: polygon(0 30%, 60% 30%, 60% 0, 100% 50%, 60% 100%, 60% 70%, 0 70%); }
x-shape[kind="arrow-left"] { clip-path: polygon(100% 30%, 40% 30%, 40% 0, 0 50%, 40% 100%, 40% 70%, 100% 70%); }
x-shape[kind="arrow-down"] { clip-path: polygon(30% 0, 70% 0, 70% 60%, 100% 60%, 50% 100%, 0 60%, 30% 60%); }
x-shape[kind="arrow-up"] { clip-path: polygon(30% 100%, 70% 100%, 70% 40%, 100% 40%, 50% 0, 0 40%, 30% 40%); }
a { color: inherit; }
/* approximate the Slides viewer's default table look */
table { border-collapse: collapse; }
th, td { border: 1px solid #D8D0BE; padding: 8px 14px; text-align: left; vertical-align: top; }
"""

LOCAL_FACES = {
    "Space Grotesk": ("space-grotesk", [300, 400, 500, 600, 700]),
    "JetBrains Mono": ("jetbrains-mono", [400, 600]),
    "Inter": ("inter", [400, 600, 700]),
}


def font_css(deck: dict, fonts_dir: Path | None) -> str:
    if fonts_dir is None:
        return "\n".join(f'@import url("{f["href"]}");' for f in deck.get("faces", {}).values() if "href" in f)
    rules = []
    for family, (slug, weights) in LOCAL_FACES.items():
        for w in weights:
            f = fonts_dir / f"@fontsource/{slug}/files/{slug}-latin-{w}-normal.woff2"
            if f.exists():
                rules.append(f'@font-face {{ font-family: "{family}"; font-weight: {w}; src: url("{f.as_uri()}"); }}')
    return "\n".join(rules)


def build_html(fonts_dir: Path | None) -> str:
    deck = json.loads((PROJECT / "deck.json").read_text(encoding="utf-8"))
    assets = json.loads((DECK / "assets.json").read_text(encoding="utf-8"))
    css = (PROJECT / "deck.css").read_text(encoding="utf-8")
    slides = []
    for sid in deck["order"]:
        html = (PROJECT / "slides" / f"{sid}.html").read_text(encoding="utf-8")
        for blob, local in assets.items():
            html = html.replace(f"/_blob/{blob}", (DECK / local).resolve().as_uri())
        slides.append(html)
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><style>"
        + font_css(deck, fonts_dir) + "\n" + css + "\n" + EXTRA_CSS
        + "</style></head><body>" + "\n".join(slides) + "</body></html>"
    )


CHECK_JS = """
() => [...document.querySelectorAll('section')].map((s, i) => {
  const top = s.getBoundingClientRect().top;
  let bottom = 0, right = 0;
  for (const el of s.querySelectorAll('*')) {
    if (el.closest('.footer') || el.closest('aside')) continue;
    const r = el.getBoundingClientRect();
    if (!r.width && !r.height) continue;
    bottom = Math.max(bottom, r.bottom - top); right = Math.max(right, r.right - s.getBoundingClientRect().left);
  }
  return {n: i + 1, id: s.id, bottom: Math.round(bottom), right: Math.round(right)};
})
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(DECK / "Evidence-Before-Autonomy.pdf"))
    ap.add_argument("--fonts-dir", default=None, help="folder holding node_modules/@fontsource-style font packages")
    ap.add_argument("--check", action="store_true", help="report slides whose content passes y=920 or x=1792")
    ap.add_argument("--png-dir", default=None, help="also save one PNG per slide here (for review)")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    fonts_dir = Path(args.fonts_dir).resolve() if args.fonts_dir else None
    with tempfile.TemporaryDirectory() as tmp:
        page_file = Path(tmp) / "deck.html"
        page_file.write_text(build_html(fonts_dir), encoding="utf-8")
        with sync_playwright() as p:
            chrome = shutil.which("google-chrome") or shutil.which("chromium")
            browser = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(page_file.as_uri(), wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            if args.check:
                bad = [r for r in page.evaluate(CHECK_JS) if r["bottom"] > 920 or r["right"] > 1792]
                for r in bad:
                    print(f"OVERFLOW slide {r['n']:>2} {r['id']}: bottom {r['bottom']} (max 920), right {r['right']} (max 1792)")
                print("overflow check:", "clean" if not bad else f"{len(bad)} slide(s) need trimming")
            if args.png_dir:
                out = Path(args.png_dir); out.mkdir(parents=True, exist_ok=True)
                for i, s in enumerate(page.query_selector_all("section"), 1):
                    s.screenshot(path=str(out / f"{i:02d}-{s.get_attribute('id')}.png"))
            page.pdf(path=args.out, width="1920px", height="1080px", print_background=True,
                     margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
            browser.close()
    print("wrote", args.out)


if __name__ == "__main__":
    main()
