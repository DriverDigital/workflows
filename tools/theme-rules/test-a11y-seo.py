#!/usr/bin/env python3
"""Mutation suite for assert-a11y-seo.py.

A check that has never failed is not a check. Every rule is run against a deliberately broken
tree and must go RED and name itself; the negative controls must stay GREEN, because a rule that
fires on everything is just as useless.

The fixture is a synthetic minimal theme built here, not a copy of a real repo, so the suite needs
no theme checkout. lint.yml runs it on every PR to this repo.

Usage:  tools/theme-rules/test-a11y-seo.py        exit 0 = every rule is live
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "assert-a11y-seo.py")
CONFIG_PATH = os.path.join(".github", "theme-rules.json")

# --- the synthetic theme ---------------------------------------------------
CONFIG = {
    "ours_prefixes": ["custom-"],
    "ours_dirs": ["frontend/"],
    "rule_modes": {"one-h1-per-template": "block"},
    "index_h1_from_header": False,
    "known": [],
}

FILES = {
    "sections/main-page.liquid": (
        "<h1>{{ page.title }}</h1>\n<div class=\"rte\">{{ page.content }}</div>\n"
        "{% schema %}{\"name\": \"Page\"}{% endschema %}\n"),
    "sections/main-product.liquid": (
        "<h1 class=\"product-title\">{{ product.title }}</h1>\n<h2>Details</h2>\n"
        "{% schema %}{\"name\": \"Product\"}{% endschema %}\n"),
    "sections/main-collection.liquid": (
        "{%- if section.settings.heading != blank -%}<h1>{{ section.settings.heading }}</h1>{%- endif -%}\n"
        "{% schema %}{\"name\": \"Collection\", \"settings\": [{\"type\": \"text\", \"id\": \"heading\"}]}{% endschema %}\n"),
    "sections/custom-hero.liquid": (
        "{%- assign heading_tag = section.settings.heading_tag -%}\n"
        "<{{ heading_tag }} class=\"hero__title\">{{ section.settings.title }}</{{ heading_tag }}>\n"
        "<h3>{{ section.settings.sub }}</h3>\n"
        "<a href=\"{{ section.settings.link }}\">Shop</a>\n"
        "{% comment %} never use onclick= or role=\"button\" here {% endcomment %}\n"
        "{% schema %}{\"name\": \"Hero\", \"settings\": [{\"type\": \"select\", \"id\": \"heading_tag\", "
        "\"default\": \"h2\", \"options\": [{\"value\": \"h1\", \"label\": \"H1\"}, {\"value\": \"h2\", \"label\": \"H2\"}]}],"
        " \"presets\": [{\"name\": \"<h1>not real markup</h1>\"}]}{% endschema %}\n"),
    "sections/custom-apps.liquid": "{% for block in section.blocks %}{% render block %}{% endfor %}\n{% schema %}{\"name\": \"Apps\", \"blocks\": [{\"type\": \"@app\"}]}{% endschema %}\n",
    "sections/vendor-widget.liquid": "<div onclick=\"go()\" tabindex=\"4\"><h1>x</h1><h3>y</h3></div>\n",
    "snippets/custom-card.liquid": "<article><h2>{{ card.title }}</h2></article>\n",
    "layout/theme.liquid": "<!doctype html><html><head>{{ content_for_header }}</head><body>{{ content_for_layout }}</body></html>\n",
    "assets/custom-slider.js": "const el = root.querySelector(`#${CSS.escape(name)}`);\nel.innerHTML = '';\n",
    "assets/vendor.min.js": "document.write('x'); el.innerHTML = data;\n",
    "frontend/entrypoints/scripts/components/custom-thing.js": "export default (el) => { el.textContent = 'ok'; };\n",
    "templates/index.json": json.dumps({"sections": {"hero": {"type": "custom-hero", "settings": {"heading_tag": "h1", "title": "Hi", "sub": "x"}}}, "order": ["hero"]}),
    "templates/page.json": json.dumps({"sections": {"main": {"type": "main-page"}}, "order": ["main"]}),
    "templates/page.landing.json": "/* editor header */\n" + json.dumps({"sections": {"hero": {"type": "custom-hero", "settings": {"heading_tag": "h2", "title": "Hi", "sub": "x"}}, "rich": {"type": "custom-hero", "settings": {"heading_tag": "h2", "title": "<h1>Typed in editor</h1>", "sub": "x"}}}, "order": ["hero", "rich"]}),
    "templates/product.json": json.dumps({"sections": {"main": {"type": "main-product"}}, "order": ["main"]}),
    "templates/collection.json": json.dumps({"sections": {"main": {"type": "main-collection", "settings": {"heading": "All"}}}, "order": ["main"]}),
    "templates/page.collab.json": json.dumps({"sections": {"apps": {"type": "custom-apps", "blocks": {"a": {"type": "shopify://apps/collabs/blocks/page/abc"}}, "block_order": ["a"]}}, "order": ["apps"]}),
    "templates/customers/login.json": json.dumps({"sections": {"main": {"type": "main-page"}}, "order": ["main"]}),
}


def build(dst):
    for rel, body in FILES.items():
        full = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(body)
    os.makedirs(os.path.join(dst, ".github"))
    with open(os.path.join(dst, CONFIG_PATH), "w") as fh:
        json.dump(CONFIG, fh)


def run(box):
    p = subprocess.run([sys.executable, GATE, "--root", box, "--verbose"],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def sub(path, old, new):
    def apply(box):
        full = os.path.join(box, path)
        text = open(full, encoding="utf-8").read()
        assert old in text, "fixture drifted: %r not in %s" % (old[:40], path)
        open(full, "w", encoding="utf-8").write(text.replace(old, new, 1))
    return apply


def append(path, extra):
    def apply(box):
        with open(os.path.join(box, path), "a", encoding="utf-8") as fh:
            fh.write(extra)
    return apply


def set_config(key, value):
    def apply(box):
        cfg = json.load(open(os.path.join(box, CONFIG_PATH)))
        cfg[key] = value
        json.dump(cfg, open(os.path.join(box, CONFIG_PATH), "w"))
    return apply


# (name, rule that must fire or None for "must stay green", mutation)
CASES = [
    ("a landing page whose hero drops from h1 to h2 leaves the page with no H1",
     "one-h1-per-template",
     sub("templates/index.json", '"heading_tag": "h1"', '"heading_tag": "h2"')),
    ("a template gaining a second H1 typed into a rich-text setting",
     "one-h1-per-template",
     sub("templates/page.json", '"type": "main-page"', '"type": "main-page", "settings": {"probe": "<h1>two</h1>"}')),
    ("a customers/ template losing its H1 is judged like any other",
     "one-h1-per-template",
     sub("templates/customers/login.json", '"type": "main-page"', '"type": "custom-hero"')),
    ("a gated heading whose setting is empty counts as absent",
     "one-h1-per-template",
     sub("templates/collection.json", '"heading": "All"', '"heading": ""')),
    ("negative control: an empty gated heading still counts the h1 outside its gate", None,
     lambda box: (sub("sections/main-collection.liquid", "{%- endif -%}\n", "{%- endif -%}\n<h1>{{ collection.title }}</h1>\n")(box),
                  sub("templates/collection.json", '"heading": "All"', '"heading": ""')(box))),
    ("a gated section.settings h1 tag whose heading is empty counts as absent",
     "one-h1-per-template",
     lambda box: (sub("sections/main-collection.liquid", "<h1>{{ section.settings.heading }}</h1>",
                      "<{{ section.settings.heading_tag }}>{{ section.settings.heading }}</{{ section.settings.heading_tag }}>")(box),
                  sub("templates/collection.json", '"heading": "All"', '"heading": "", "heading_tag": "h1"')(box))),
    ("a gated assigned h1 tag whose heading is empty counts as absent",
     "one-h1-per-template",
     lambda box: (sub("sections/main-collection.liquid", "{%- if section.settings.heading",
                      "{%- assign tag = section.settings.heading_tag -%}\n{%- if section.settings.heading")(box),
                  sub("sections/main-collection.liquid", "<h1>{{ section.settings.heading }}</h1>",
                      "<{{ tag }}>{{ section.settings.heading }}</{{ tag }}>")(box),
                  sub("templates/collection.json", '"heading": "All"', '"heading": "", "heading_tag": "h1"')(box))),
    ("negative control: a gated h1 tag whose heading is set still counts", None,
     lambda box: (sub("sections/main-collection.liquid", "<h1>{{ section.settings.heading }}</h1>",
                      "<{{ section.settings.heading_tag }}>{{ section.settings.heading }}</{{ section.settings.heading_tag }}>")(box),
                  sub("templates/collection.json", '"heading": "All"', '"heading": "All", "heading_tag": "h1"')(box))),
    ("a section whose own markup jumps h1 -> h3",
     "heading-skip",
     append("sections/custom-hero.liquid", "\n<h1>probe</h1>\n<h3>probe</h3>\n")),
    ("an inline onclick handler", "no-onclick",
     append("sections/custom-hero.liquid", '\n<a onclick="go()">x</a>\n')),
    ("a div dressed up as a button", "no-faked-button",
     append("sections/custom-hero.liquid", '\n<div role="button">x</div>\n')),
    ("a div dressed up as a button, its attributes split across lines", "no-faked-button",
     append("sections/custom-hero.liquid", '\n<div class="x"\n  role="button">x</div>\n')),
    ("a positive tabindex", "no-positive-tabindex",
     append("sections/custom-hero.liquid", '\n<a tabindex="3">x</a>\n')),
    ("a shopify:// URL reaching an href", "no-shopify-scheme-in-href",
     append("sections/custom-hero.liquid", '\n<a href="shopify://collections/all">x</a>\n')),
    ("innerHTML used to build markup from data", "no-innerhtml-injection",
     append("assets/custom-slider.js", "\nel.innerHTML = userSuppliedName;\n")),
    ("innerHTML from data, followed on the same line by a clearing assignment", "no-innerhtml-injection",
     append("assets/custom-slider.js", "\nel.innerHTML = data; scratch.innerHTML = '';\n")),
    ("innerHTML injection inside the frontend/ source tree", "no-innerhtml-injection",
     append("frontend/entrypoints/scripts/components/custom-thing.js", "\nel.innerHTML = data;\n")),
    ("a section reintroducing the parser-blocking script_tag filter, even a vendor one",
     "no-script-tag-filter",
     append("sections/vendor-widget.liquid", "\n{{ 'x.js' | asset_url | script_tag }}\n")),
    ("script_tag in a Liquid template, outside sections and layout", "no-script-tag-filter",
     append("templates/gift_card.liquid", "\n{{ 'x.js' | asset_url | script_tag }}\n")),
    ("a deprecated JS API", "no-deprecated-js-api",
     append("assets/custom-slider.js", "\nconst id = seed.substr(2, 9);\n")),
    ("a deprecated JS API after a same-line block comment", "no-deprecated-js-api",
     append("assets/custom-slider.js", "\n/* legacy */ document.write(data);\n")),
    ("innerHTML concatenation with +=", "no-innerhtml-injection",
     append("assets/custom-slider.js", "\nel.innerHTML += userSuppliedMarkup;\n")),
    ("innerHTML injection with the = on the next line", "no-innerhtml-injection",
     append("assets/custom-slider.js", "\nel.innerHTML\n  = userSuppliedName;\n")),
    ("innerHTML injection after a JS string holding '/*'", "no-innerhtml-injection",
     append("assets/custom-slider.js", "\nconst glob = '/*';\nel.innerHTML = data;\n")),
    ("innerHTML injection after a // comment holding '/*'", "no-innerhtml-injection",
     append("assets/custom-slider.js", "\n// legacy /* markers\nel.innerHTML = data;\n/* end */\n")),
    ("innerHTML injection past the 100th character of a line", "no-innerhtml-injection",
     append("assets/custom-slider.js", "\nconst %s = 1; el.innerHTML = data;\n" % ("a" * 100))),
    ("a section emitting the same dynamic h1 tag twice", "one-h1-per-template",
     append("sections/custom-hero.liquid", "\n<{{ heading_tag }}>again</{{ heading_tag }}>\n")),
    ("a section emitting a section.settings h1 tag twice", "one-h1-per-template",
     lambda box: (append("sections/custom-hero.liquid",
                         "\n<{{ section.settings.heading_tag }}>a</{{ section.settings.heading_tag }}>"
                         "\n<{{ section.settings.heading_tag }}>b</{{ section.settings.heading_tag }}>\n")(box),
                  sub("sections/custom-hero.liquid", "<{{ heading_tag }} class", "<h2 class")(box),
                  sub("sections/custom-hero.liquid", "</{{ heading_tag }}>\n<h3>", "</h2>\n<h3>")(box))),

    # --- negative controls -------------------------------------------------
    ("negative control: the unmutated fixture is clean", None, lambda box: None),
    ("negative control: vendor files are out of scope for the scoped rules", None,
     append("sections/vendor-widget.liquid", '\n<span role="button" tabindex="9" onclick="x()">v</span>\n')),
    ("negative control: innerHTML = '' only clears", None,
     append("assets/custom-slider.js", "\nel.innerHTML = '';\n")),
    ("negative control: innerHTML = '' split across two lines only clears", None,
     append("assets/custom-slider.js", "\nel.innerHTML =\n  '';\n")),
    ("negative control: innerHTML = '' with no semicolon, before another statement", None,
     append("assets/custom-slider.js", "\nel.innerHTML = ''\nrender(data)\n")),
    ("negative control: innerHTML = '' with a trailing line comment and no semicolon", None,
     append("assets/custom-slider.js", "\nel.innerHTML = '' // reset content\n")),
    ("negative control: code inside a multi-line JS block comment", None,
     append("assets/custom-slider.js", "\n/*\nel.innerHTML = data;\ndocument.write(data);\n*/\n")),
    ("negative control: '/*' inside a JS string does not hide or open a comment", None,
     append("assets/custom-slider.js", "\nconst glob = '*/*';\nel.innerHTML = '';\n")),
    ("negative control: comparing innerHTML is not assigning it", None,
     append("assets/custom-slider.js", "\nif (el.innerHTML === '') { el.innerHTML = ''; }\n")),
    ("negative control: CSS.escape() is a modern API", None,
     append("assets/custom-slider.js", "\nconst q = CSS.escape(name);\n")),
    ("negative control: stylesheet_tag is not script_tag", None,
     append("sections/custom-hero.liquid", "\n{{ 'x.css' | asset_url | stylesheet_tag }}\n")),
    ("negative control: a comment quoting the thing it forbids", None,
     append("sections/custom-hero.liquid", '\n{% comment %} onclick= and role="button" are banned {% endcomment %}\n')),
    ("negative control: onclick inside a multi-line {% comment %}", None,
     append("sections/custom-hero.liquid", '\n{%- comment -%}\n<a onclick="go()">old</a>\n{%- endcomment -%}\n')),
    ("negative control: role=button inside a multi-line <!-- --> comment", None,
     append("sections/custom-hero.liquid", '\n<!--\n<div role="button">old</div>\n-->\n')),
    ("negative control: a commented-out h2 -> h5 is not a heading skip", None,
     append("sections/custom-hero.liquid", '\n{% comment %}\n<h2>a</h2>\n<h5>b</h5>\n{% endcomment %}\n')),
    ("a live onclick right after a closed multi-line comment still fires", "no-onclick",
     append("sections/custom-hero.liquid", '\n{% comment %}\nold\n{% endcomment %}<a onclick="go()">x</a>\n')),
    ("negative control: an h1 inside a {% schema %} preset is not rendered markup", None,
     sub("sections/custom-hero.liquid", '"name": "Hero"', '"name": "Hero", "probe": "<h1>x</h1>"')),
    ("negative control: `/*` and `*/` in two template strings do not hide the H1 between them", None,
     lambda box: (sub("templates/page.landing.json", '"sub": "x"', '"sub": "x /*"')(box),
                  sub("templates/page.landing.json", '"sub": "x"', '"sub": "*/ x"')(box))),
    ("negative control: an app-block page is unjudged, never failed", None,
     sub("templates/page.collab.json", '"order": ["apps"]', '"order": ["apps"] ')),
    ("negative control: an app-block page gated per collection is unjudged, never failed", None,
     sub("templates/page.collab.json", '"type": "custom-apps",', '"type": "custom-apps", "settings": {"limit_to_collections": ["x"]},')),
    ("negative control: a page.content section with one theme H1 is unjudged for extras", None,
     sub("templates/page.json", '"order": ["main"]', '"order": ["main"] ')),
    ("negative control: with index_h1_from_header the homepage needs zero own H1", None,
     lambda box: (set_config("index_h1_from_header", True)(box),
                  sub("templates/index.json", '"heading_tag": "h1"', '"heading_tag": "h2"')(box))),
    ("negative control: a known finding is reported but does not block", None,
     lambda box: (sub("templates/index.json", '"heading_tag": "h1"', '"heading_tag": "h2"')(box),
                  set_config("known", [{"rule": "one-h1-per-template", "path": "templates/index.json",
                                        "reason": "ticketed"}])(box))),
    ("negative control: the default rule_modes (H1 on warn) reports a missing H1 without blocking", None,
     lambda box: (set_config("rule_modes", {})(box),
                  sub("templates/index.json", '"heading_tag": "h1"', '"heading_tag": "h2"')(box))),
    ("negative control: a rule set to \"off\" says nothing", None,
     lambda box: (set_config("rule_modes", {"one-h1-per-template": "off"})(box),
                  sub("templates/index.json", '"heading_tag": "h1"', '"heading_tag": "h2"')(box))),
    ("negative control: innerHTML on \"warn\" reports without blocking", None,
     lambda box: (set_config("rule_modes", {"no-innerhtml-injection": "warn"})(box),
                  append("assets/custom-slider.js", "\nel.innerHTML = data;\n")(box))),
    ("a warned rule does not silence the others", "no-onclick",
     lambda box: (set_config("rule_modes", {"one-h1-per-template": "warn"})(box),
                  append("sections/custom-hero.liquid", '\n<a onclick="go()">x</a>\n')(box))),
    ("a product template whose sections render no h1 has none without the layout fallback",
     "one-h1-per-template",
     sub("sections/main-product.liquid", "<h1 class=\"product-title\">{{ product.title }}</h1>", "<h2 class=\"product-title\">{{ product.title }}</h2>")),
    ("the layout fallback supplies the h1 on a product template whose sections render none", None,
     lambda box: (set_config("layout_h1_fallback", True)(box),
                  sub("sections/main-product.liquid", "<h1 class=\"product-title\">{{ product.title }}</h1>", "<h2 class=\"product-title\">{{ product.title }}</h2>")(box))),
    ("the layout fallback does not cover the homepage", "one-h1-per-template",
     lambda box: (set_config("layout_h1_fallback", True)(box),
                  sub("templates/index.json", '"heading_tag": "h1"', '"heading_tag": "h2"')(box))),
    ("the layout fallback does not cover a template that opts out of the layout", "one-h1-per-template",
     lambda box: (set_config("layout_h1_fallback", True)(box),
                  sub("templates/product.json", '{"sections"', '{"layout": false, "sections"')(box),
                  sub("sections/main-product.liquid", "<h1 class=\"product-title\">{{ product.title }}</h1>", "<h2 class=\"product-title\">{{ product.title }}</h2>")(box))),
    ("the layout fallback does not hide a second h1", "one-h1-per-template",
     lambda box: (set_config("layout_h1_fallback", True)(box),
                  sub("templates/product.json", '"type": "main-product"', '"type": "main-product", "settings": {"probe": "<h1>two</h1>"}')(box))),
    ("an unknown rule name or mode in rule_modes is a config error, exit 2", "exit-2",
     set_config("rule_modes", {"no-such-rule": "warn"})),
    ("a config that is not valid JSON is a config error, exit 2", "exit-2",
     append(CONFIG_PATH, ",")),
]


def main():
    box = tempfile.mkdtemp(prefix="a11y-seo-test-")
    failures = []
    try:
        pristine = os.path.join(box, "pristine")
        build(pristine)
        code, out = run(pristine)
        if code != 0:
            print("BASELINE IS NOT GREEN -- fix the fixture before trusting this suite:\n" + out)
            return 2
        print("  PASS  baseline: the synthetic theme is clean")
        for name, expect, mutate in CASES:
            work = os.path.join(box, "case")
            shutil.rmtree(work, ignore_errors=True)
            shutil.copytree(pristine, work)
            mutate(work)
            code, out = run(work)
            if expect is None:
                ok = code == 0
                detail = "expected green, got exit %d\n%s" % (code, out)
            elif expect == "exit-2":
                ok = code == 2
                detail = "expected exit 2 (config error), got exit %d\n%s" % (code, out)
            else:
                ok = code == 1 and expect in out
                detail = "expected exit 1 naming %r, got exit %d\n%s" % (expect, code, out)
            print("  %s  %s" % ("PASS " if ok else "FAIL ", name))
            if not ok:
                failures.append((name, detail))
    finally:
        shutil.rmtree(box, ignore_errors=True)

    if failures:
        print("\n%d case(s) failed:" % len(failures))
        for name, detail in failures:
            print("\n--- %s\n%s" % (name, detail))
        return 1
    print("\nRESULT: every rule fails when it should, and stays quiet when it should.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
