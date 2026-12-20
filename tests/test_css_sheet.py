"""One sheet for the rules the site's pages share.

A page links tuju.css and keeps a style block only for what it uses alone, or for a rule it has
drifted from the common one (body and h2 differ on the review and layout pages). These tests stop
a copy of a shared rule growing back inside a page, and keep every page pointing at the sheet.
The app's bundled copies are made from these pages by android/tools/build_map_asset.py, which
copies the sheet beside them and fails when that copy is stale.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "tuju.css"

# page -> the href it links
PAGES = {
    "index.html": "tuju.css",
    "meter/index.html": "../tuju.css",
    "review/index.html": "../tuju.css",
    "data/layout-editor.html": "../tuju.css",
    "exp/layout/index.html": "../../tuju.css",
}
# pages that use nothing the sheet carries
OTHER_PAGES = ["data/map-reading-notes.html"]

RULE = re.compile(r"(?m)^([^{}\n]+\{[^{}]*\})[ \t]*$")


def rules(text):
    return {re.sub(r"\s+", " ", r).strip() for r in RULE.findall(text)}


def sheet_rules():
    return rules(SHEET.read_text(encoding="utf-8"))


def page_rules(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    css = "".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.S))
    return rules(css)


def test_each_page_links_the_sheet_once():
    for name, href in PAGES.items():
        text = (ROOT / name).read_text(encoding="utf-8")
        assert text.count('rel="stylesheet"') == 1, name
        assert f'href="{href}"' in text, name


def test_no_page_repeats_a_rule_the_sheet_carries():
    shared = sheet_rules()
    for name in list(PAGES) + OTHER_PAGES:
        repeated = page_rules(name) & shared
        assert not repeated, (name, sorted(repeated))


def test_no_page_styles_a_sheet_selector_differently():
    selectors = {r.split("{")[0].strip() for r in sheet_rules()}
    for name in list(PAGES) + OTHER_PAGES:
        drifted = [r for r in page_rules(name) if r.split("{")[0].strip() in selectors]
        assert not drifted, (name, drifted)


def test_the_app_bundles_the_same_sheet():
    bundled = ROOT / "android/app/src/main/assets/tuju.css"
    assert bundled.read_text(encoding="utf-8") == SHEET.read_text(encoding="utf-8")
