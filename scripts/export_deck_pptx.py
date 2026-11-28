"""Export the slide deck (deck/project/) to an animated PowerPoint backup.

    uv run --group pdf python scripts/export_deck_pptx.py
        # writes deck/Evidence-Before-Autonomy.pptx

How it works: each slide is rendered with headless Chrome into layers. The background,
eyebrow, title and footer form a base picture. Every other block (a table, a card, a
statement, a row of cards split into its cards) becomes its own transparent picture,
placed exactly where it sits on the slide and given a Fade entrance on click, in reading
order. The cover builds automatically. Slides change with a Fade transition, speaker notes
come from each slide's <aside>, and links stay clickable.

The pictures keep the deck pixel-identical to the browser version, but their text cannot be
edited in PowerPoint: edit the Slides artifact (deck/project/) and re-run this script.
Needs Google Chrome (or `playwright install chromium`). Pass --fonts-dir as for
export_deck_pdf.py when offline.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_deck_pdf import DECK, EXTRA_CSS, PROJECT, font_css  # noqa: E402

SCALE = 1.5          # capture at 2880 x 1620 for sharp projection
EMU_PER_PX = 6350    # 13.333 in = 12,192,000 EMU over 1920 px
AUTO_SLIDES = {"cover"}  # these build by themselves instead of on click

LAYER_CSS = """
html, body { background: transparent !important; }
body.base [data-unit], body.base [data-unit] * { visibility: hidden !important; }
body.cap, body.cap section { background: transparent !important; }
body.cap section * { visibility: hidden !important; }
body.cap [data-on], body.cap [data-on] * { visibility: visible !important; }
"""

# Marks the animation units of the only section on the page and returns their boxes.
UNITS_JS = """
() => {
  const s = document.querySelector('section');
  const sr = s.getBoundingClientRect();
  const isBase = el => el.tagName === 'ASIDE' || el.classList.contains('footer') ||
      el.classList.contains('eyebrow') || /^H[12]$/.test(el.tagName);
  const area = el => { const r = el.getBoundingClientRect(); return r.width * r.height; };
  const units = [];
  for (const el of s.children) {
    if (isBase(el)) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const cs = getComputedStyle(el);
    const kids = [...el.children].filter(k => area(k) > 10000);
    const horizontal = (cs.display.includes('flex') && !cs.flexDirection.startsWith('column')) ||
                       cs.display.includes('grid');
    if (el.tagName !== 'TABLE' && horizontal && kids.length >= 2 && kids.length <= 4 &&
        kids.length === el.children.length) units.push(...kids);
    else units.push(el);
  }
  units.forEach((el, i) => el.setAttribute('data-unit', i));
  const box = el => { const r = el.getBoundingClientRect();
    return {x: r.left - sr.left, y: r.top - sr.top, w: r.width, h: r.height}; };
  const links = [...s.querySelectorAll('a[href]')].map(a => ({href: a.href, ...box(a)}));
  const notes = (s.querySelector('aside') || {}).textContent || '';
  return {units: units.map(box), links, notes: notes.trim()};
}
"""


def slide_html(sid: str, index: int, deck: dict, fonts_dir: Path | None) -> str:
    assets = json.loads((DECK / "assets.json").read_text(encoding="utf-8"))
    html = (PROJECT / "slides" / f"{sid}.html").read_text(encoding="utf-8")
    for blob, local in assets.items():
        html = html.replace(f"/_blob/{blob}", (DECK / local).resolve().as_uri())
    css = (PROJECT / "deck.css").read_text(encoding="utf-8")
    counter = f"body {{ counter-reset: page {index - 1}; }}"
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>" + font_css(deck, fonts_dir)
            + "\n" + css + "\n" + EXTRA_CSS + "\n" + counter + "\n" + LAYER_CSS
            + "</style></head><body>" + html + "</body></html>")


def render(deck: dict, fonts_dir: Path | None, out: Path) -> list[dict]:
    from playwright.sync_api import sync_playwright

    slides = []
    with sync_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        browser = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=SCALE)
        for n, sid in enumerate(deck["order"], 1):
            f = out / f"{sid}.html"
            f.write_text(slide_html(sid, n, deck, fonts_dir), encoding="utf-8")
            page.goto(f.as_uri(), wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            info = page.evaluate(UNITS_JS)
            page.evaluate("document.body.className = 'base'")
            base = out / f"{n:02d}-base.png"
            page.screenshot(path=str(base), clip={"x": 0, "y": 0, "width": 1920, "height": 1080})
            layers = []
            for i, b in enumerate(info["units"]):
                page.evaluate(f"""() => {{ document.body.className = 'cap';
                    document.querySelectorAll('[data-on]').forEach(e => e.removeAttribute('data-on'));
                    document.querySelector('[data-unit="{i}"]').setAttribute('data-on', ''); }}""")
                pad = 12
                x0, y0 = max(0, b["x"] - pad), max(0, b["y"] - pad)
                x1, y1 = min(1920, b["x"] + b["w"] + pad), min(1080, b["y"] + b["h"] + pad)
                clip = {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}
                png = out / f"{n:02d}-u{i}.png"
                page.screenshot(path=str(png), clip=clip, omit_background=True)
                layers.append({"png": png, **clip})
            slides.append({"id": sid, "base": base, "layers": layers, "links": info["links"],
                           "notes": info["notes"]})
            print(f"slide {n:2d} {sid}: {len(layers)} animated block(s)")
        browser.close()
    return slides


P = "http://schemas.openxmlformats.org/presentationml/2006/main"


def fade_effect(ctn: list[int], spid: int, delay: int, node_type: str) -> str:
    a, b, c = ctn[0], ctn[0] + 1, ctn[0] + 2
    ctn[0] += 3
    return (f'<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" '
            f'nodeType="{node_type}"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
            f'<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/>'
            f'</p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst>'
            f'<p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to>'
            f'<p:strVal val="visible"/></p:to></p:set><p:animEffect transition="in" filter="fade">'
            f'<p:cBhvr><p:cTn id="{c}" dur="500"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr>'
            f'</p:animEffect></p:childTnLst></p:cTn></p:par>')


def timing_xml(spids: list[int], auto: bool) -> str:
    ctn = [3]
    groups = []
    if auto:
        gid = ctn[0]; ctn[0] += 1
        inner_id = ctn[0]; ctn[0] += 1
        effects = "".join(fade_effect(ctn, s, 300 + 350 * i, "afterEffect" if i == 0 else "withEffect")
                          for i, s in enumerate(spids))
        groups.append(f'<p:par><p:cTn id="{gid}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
                      f'<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
                      f'<p:par><p:cTn id="{inner_id}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                      f'<p:childTnLst>{effects}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
    else:
        for s in spids:
            gid = ctn[0]; ctn[0] += 1
            inner_id = ctn[0]; ctn[0] += 1
            eff = fade_effect(ctn, s, 0, "clickEffect")
            groups.append(f'<p:par><p:cTn id="{gid}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
                          f'</p:stCondLst><p:childTnLst><p:par><p:cTn id="{inner_id}" fill="hold"><p:stCondLst>'
                          f'<p:cond delay="0"/></p:stCondLst><p:childTnLst>{eff}</p:childTnLst></p:cTn></p:par>'
                          f'</p:childTnLst></p:cTn></p:par>')
    return (f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" '
            f'nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" '
            f'dur="indefinite" nodeType="mainSeq"><p:childTnLst>{"".join(groups)}</p:childTnLst></p:cTn>'
            f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>'
            f'</p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl>'
            f'</p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')


def build_pptx(deck: dict, slides: list[dict], path: Path) -> None:
    from pptx import Presentation
    from pptx.util import Emu

    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(1920 * EMU_PER_PX), Emu(1080 * EMU_PER_PX)
    blank = prs.slide_layouts[6]
    px = lambda v: Emu(int(round(v * EMU_PER_PX)))  # noqa: E731
    prs.core_properties.title = deck.get("title", "")
    for s in slides:
        slide = prs.slides.add_slide(blank)
        base = slide.shapes.add_picture(str(s["base"]), 0, 0, prs.slide_width, prs.slide_height)
        base.name = "Slide background"
        spids = []
        for i, L in enumerate(s["layers"], 1):
            pic = slide.shapes.add_picture(str(L["png"]), px(L["x"]), px(L["y"]), px(L["width"]), px(L["height"]))
            pic.name = f"Block {i}"
            spids.append(pic.shape_id)
        for L in s["links"]:
            box = slide.shapes.add_shape(1, px(L["x"]), px(L["y"]), px(L["w"]), px(L["h"]))
            box.fill.background(); box.line.fill.background(); box.shadow.inherit = False
            box.click_action.hyperlink.address = L["href"]
            box.name = "Link"
        if s["notes"]:
            slide.notes_slide.notes_text_frame.text = s["notes"]
        sld = slide._element
        trans = etree.fromstring(f'<p:transition xmlns:p="{P}" spd="med"><p:fade/></p:transition>')
        clr = sld.find(f"{{{P}}}clrMapOvr")
        anchor = clr if clr is not None else sld.find(f"{{{P}}}cSld")
        anchor.addnext(trans)
        if spids:
            trans.addnext(etree.fromstring(timing_xml(spids, s["id"] in AUTO_SLIDES)))
    prs.save(str(path))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(DECK / "Evidence-Before-Autonomy.pptx"))
    ap.add_argument("--fonts-dir", default=None, help="folder holding node_modules/@fontsource-style font packages")
    args = ap.parse_args()
    deck = json.loads((PROJECT / "deck.json").read_text(encoding="utf-8"))
    fonts_dir = Path(args.fonts_dir).resolve() if args.fonts_dir else None
    with tempfile.TemporaryDirectory() as tmp:
        slides = render(deck, fonts_dir, Path(tmp))
        build_pptx(deck, slides, Path(args.out))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
