#!/usr/bin/env python3
"""Static ADA + SEO invariants for the theme code this repo owns.

Every rule exists because a real defect shipped somewhere. A rule that never catches anything,
or that fires on code we deliberately keep, does not belong here.

Scope is deliberately narrow:
  * Files the repo authored (prefixes and directories in its `.github/theme-rules.json`), plus
    every template. Vendor theme files are upstream's to fix; findings there are noise nobody can
    act on. The one theme-wide rule is `no-script-tag-filter`, which guards a property of
    the rendered document rather than of a file we own.
  * Only what is decidable without rendering. Contrast, touch-target size and focus order need
    layout and stay manual.
  * Nothing `theme check` already covers (alt text, image dimensions, Liquid syntax).

Usage:  assert-a11y-seo.py [--root <theme dir>] [--config <json>] [--verbose]
        --root defaults to the parent of this script's folder, --config to <root>/.github/theme-rules.json.
Exit 0 = clean, 1 = new finding, 2 = the checker itself could not run.

Config (`.github/theme-rules.json` in the theme repo, all keys optional):
  ours_prefixes          basenames that start with these are ours (e.g. ["custom-", "avara-"])
  ours_dirs              directories whose files are all ours (e.g. ["frontend/"])
  rule_modes             {rule name: "block" | "warn" | "off"}. Default: every rule blocks except
                         `one-h1-per-template`, which warns. That count is static: a vendor theme
                         that renders headings through snippets, or in several conditional
                         branches, makes it over- or under-count (40 to 80 raw findings
                         per Prestige/Focal theme). Calibrate against the rendered
                         DOM (count <h1> with <template> content stripped), move the confirmed
                         defects to `known`, then flip it to "block". A repo whose own JS already
                         leans on `innerHTML` for Section Rendering API HTML starts
                         `no-innerhtml-injection` on "warn" the same way.
  index_h1_from_header   true when the layout/header emits the homepage's <h1> itself
  layout_h1_fallback     true when layout/theme.liquid emits a hidden <h1> on any page other than
                         the homepage whose sections render none
  opaque_section_types   section types that render markup this checker cannot see
  collection_gate_keys   settings that show or hide a section per collection at request time
  known                  [{"rule", "path", "reason"}] findings that predate the gate, each ticketed

"""
import json
import os
import re
import sys
import traceback

DEFAULT_CONFIG = {
    "ours_prefixes": [],
    "ours_dirs": [],
    "rule_modes": {"one-h1-per-template": "warn"},
    "index_h1_from_header": False,
    "layout_h1_fallback": False,
    "opaque_section_types": [],
    "collection_gate_keys": ["hide_on_collections", "limit_to_collections"],
    "known": [],
}

_READ_CACHE = {}
ROOT = None
CFG = None


def parse_args(argv):
    opts = {"root": None, "config": None, "verbose": False}
    i = 0
    while i < len(argv):
        if argv[i] == "--root" and i + 1 < len(argv):
            opts["root"] = argv[i + 1]
            i += 2
        elif argv[i] == "--config" and i + 1 < len(argv):
            opts["config"] = argv[i + 1]
            i += 2
        else:
            if argv[i] == "--verbose":
                opts["verbose"] = True
            i += 1
    return opts


def load_config(path):
    cfg = dict(DEFAULT_CONFIG)
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            cfg.update(json.load(fh))
    return cfg


def read(path):
    """Cached: the rules scan overlapping file sets, and the process is single-pass."""
    if path not in _READ_CACHE:
        with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as fh:
            _READ_CACHE[path] = fh.read()
    return _READ_CACHE[path]


def ours(paths):
    prefixes = tuple(CFG["ours_prefixes"])
    dirs = tuple(d if d.endswith("/") else d + "/" for d in CFG["ours_dirs"])
    out = []
    for p in paths:
        if prefixes and os.path.basename(p).startswith(prefixes):
            out.append(p)
        elif dirs and p.startswith(dirs):
            out.append(p)
    return out


def walk(*dirs):
    """Top-level files of each directory, relative to ROOT."""
    out = []
    for d in dirs:
        full = os.path.join(ROOT, d)
        if not os.path.isdir(full):
            continue
        out += [os.path.join(d, f) for f in sorted(os.listdir(full))
                if os.path.isfile(os.path.join(full, f))]
    return out


def walk_tree(d):
    """Every file under a directory, relative to ROOT (for `frontend/`-style source trees)."""
    out = []
    full = os.path.join(ROOT, d)
    if not os.path.isdir(full):
        return out
    for dirpath, dirnames, filenames in os.walk(full):
        dirnames[:] = [x for x in dirnames if x != "node_modules"]
        for f in sorted(filenames):
            out.append(os.path.relpath(os.path.join(dirpath, f), ROOT))
    return out


def strip_json_comments(text):
    """Comments outside JSON strings only; a value like "a /* b" is kept."""
    return re.sub(r'("(?:\\.|[^"\\])*")|/\*.*?\*/', lambda m: m.group(1) or "", text, flags=re.S)


def strip_schema(text):
    return re.sub(r"\{%-?\s*schema\s*-?%\}.*?\{%-?\s*endschema\s*-?%\}", "", text, flags=re.S)


CODE_LINE = re.compile(r"\s*(//|/\*|\*\s|\{%-?\s*comment|<!--)")
LEADING_BLOCK_COMMENT = re.compile(r"^\s*/\*.*?\*/")
COMMENT_REGION = re.compile(r"\{%-?\s*comment\s*-?%\}.*?\{%-?\s*endcomment\s*-?%\}|<!--.*?-->", re.S)


JS_STRING_OR_COMMENT = re.compile(
    r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/""", re.S)


def blank_comments(text):
    """Liquid and HTML comment regions emptied but their newlines kept, so line numbers hold."""
    return COMMENT_REGION.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def code_text(path):
    """The file with its comments emptied. In JS, `//` and `/* */` are matched only outside string
    literals and each other, so '*/*' in a string or `/*` in a line comment cannot open a fake
    region; a regex literal holding `/*` or `//` still can."""
    text = blank_comments(read(path))
    if path.endswith(".js"):
        text = JS_STRING_OR_COMMENT.sub(
            lambda m: m.group(1) or "\n" * m.group(0).count("\n"), text)
    return text


def grep(paths, pattern):
    """Line matches, skipping comments: a comment quoting the thing it forbids is the classic
    false positive. The whole-file pre-filter is a speed-up, not a semantic change."""
    rx = re.compile(pattern)
    hits = []
    for p in paths:
        text = read(p)
        if not rx.search(text):
            continue
        for n, line in enumerate(code_text(p).splitlines(), 1):
            if CODE_LINE.match(LEADING_BLOCK_COMMENT.sub("", line)):
                continue
            if rx.search(line):
                hits.append((p, n, line.strip()[:100]))
    return hits


# --------------------------------------------------------------------------
# Rules. Each returns a list of (path, line_or_None, detail).
# --------------------------------------------------------------------------

def _enabled_types(node, out):
    if isinstance(node, dict):
        if node.get("disabled"):
            return
        if node.get("type"):
            out.add(node["type"])
        for key, value in node.items():
            if key != "type":
                _enabled_types(value, out)
    elif isinstance(node, list):
        for value in node:
            _enabled_types(value, out)


def _is_opaque(sections, ctx):
    """True when something on the page renders markup this checker cannot see: an app block,
    a section that prints `page.content` or `article.content` typed in Admin, or a type the
    config names. Failing those would be a probe reporting a number it never measured."""
    types = set()
    _enabled_types(sections, types)
    if any(t.startswith("shopify://apps/") for t in types):
        return True
    return bool(types & ctx["opaque_types"])


def _collection_gates(node, out):
    if isinstance(node, dict):
        if node.get("disabled"):
            return
        for key, value in node.items():
            if key in CFG["collection_gate_keys"] and value:
                out.append(key)
            elif isinstance(value, (dict, list)):
                _collection_gates(value, out)
    elif isinstance(node, list):
        for value in node:
            _collection_gates(value, out)


def _is_collection_gated(sections):
    """A section shown or hidden per collection at request time makes the static count wrong in
    both directions. Gating can only REMOVE a heading, so zero is still a real defect."""
    found = []
    _collection_gates(sections, found)
    return bool(found)


def rule_one_h1_source_per_template(ctx):
    """A template must supply exactly one <h1> source. Lighthouse has no H1 audit, `theme check`
    has no WCAG coverage, and a visually-hidden H1 is invisible in review: 17 of 38 live pages on
    one store rendered none while scoring Accessibility 100."""
    out = []
    for path in ctx["templates"]:
        base = os.path.basename(path)
        try:
            data = json.loads(strip_json_comments(read(path)))
        except ValueError as exc:
            out.append((path, None, "template is not valid JSON: %s" % exc))
            continue
        sections = data.get("sections") or {}
        count = sum(_h1_sources(s, ctx) for s in sections.values())
        is_index = base.startswith("index")
        header_h1 = 1 if (CFG["index_h1_from_header"] and is_index) else 0
        supplied = count + header_h1
        uses_theme_layout = data.get("layout", "theme") == "theme"
        if supplied == 0 and CFG["layout_h1_fallback"] and not is_index and uses_theme_layout:
            supplied = 1

        # Gating is checked first and wins: a template can be both gated and opaque, and gating
        # is the weaker claim.
        if _is_collection_gated(sections):
            ctx["unjudged"].append(path)
            if supplied == 0 and not _is_opaque(sections, ctx):
                out.append((path, None,
                            "no <h1> source at all; per-collection gating cannot conjure one, "
                            "so every collection using this template renders zero"))
            continue
        if _is_opaque(sections, ctx):
            ctx["unjudged"].append(path)
            if supplied >= 2:
                out.append((path, None,
                            "%d <h1> sources in the theme, plus an app block or Admin page body "
                            "that may add more" % supplied))
            continue
        if supplied != 1:
            out.append((path, None,
                        "%d enabled <h1> source(s); a page needs exactly one" % supplied))
    return out


def _h1_sources(node, ctx):
    """<h1> a section contributes: from its own Liquid, and from rich-text settings typed in the
    theme editor. Disabled blocks do not count. Any string setting can be rich text."""
    total = 0
    if isinstance(node, dict):
        if node.get("disabled"):
            return 0
        stype = node.get("type")
        if stype and stype in ctx["section_h1"]:
            total += ctx["section_h1"][stype](node.get("settings") or {})
        for key, value in node.items():
            if key == "type":
                continue
            if isinstance(value, str):
                total += len(re.findall(r"<h1\b", value))
            elif isinstance(value, (dict, list)):
                total += _h1_sources(value, ctx)
    elif isinstance(node, list):
        for value in node:
            total += _h1_sources(value, ctx)
    return total


def rule_heading_skip_within_section(ctx):
    """A section whose own markup jumps h1 -> h3 fails axe heading-order wherever it lands."""
    out = []
    for path in ctx["liquid"]:
        body = blank_comments(strip_schema(read(path)))
        levels = [int(m.group(1)) for m in re.finditer(r"<h([1-6])[\s>]", body)]
        skips = ["h%d->h%d" % (a, b) for a, b in zip(levels, levels[1:]) if b > a + 1]
        if skips:
            out.append((path, None, "own markup skips a level: %s" % ", ".join(sorted(set(skips)))))
    return out


def rule_no_onclick(ctx):
    """An inline handler is invisible to keyboard users and to every listener-removal path."""
    return grep(ctx["liquid"], r"\sonclick\s*=")


def rule_no_faked_button(ctx):
    """A div with role=button gets no keyboard activation, focus or form semantics for free.
    Matched over the whole file, since the tag's attributes often span lines."""
    rx = re.compile(r"<(?:div|span)\b[^>]*role=[\"']button")
    out = []
    for p in ctx["liquid"]:
        text = blank_comments(read(p))
        lines = text.splitlines()
        for m in rx.finditer(text):
            n = text.count("\n", 0, m.start()) + 1
            out.append((p, n, lines[n - 1].strip()[:100]))
    return out


def rule_no_positive_tabindex(ctx):
    """tabindex > 0 rewrites the tab order for the whole document. Use 0 or -1."""
    return grep(ctx["liquid"] + ctx["js"], r"tabindex\s*=\s*[\"'][1-9]")


def rule_no_shopify_scheme_in_href(ctx):
    """shopify:// resolves in schema defaults and is a dead link once it reaches the DOM."""
    return grep(ctx["liquid"] + ctx["js"],
                r"href\s*=\s*[\"'][^\"']*shopify://|location\.(?:assign|href)\s*=\s*[\"']shopify://")


def rule_no_innerhtml_injection(ctx):
    """DOM APIs over innerHTML. Clearing with '' is fine; building markup from data, with = or +=,
    is not."""
    assignment = re.compile(r"\.innerHTML\s*(?:\+=|=(?!=))\s*([^;\n]*)")
    clears = re.compile(r"""(?:''|"")\s*(?://.*)?""")
    out = []
    for p in ctx["js"]:
        text = code_text(p)
        lines = text.splitlines()
        for m in assignment.finditer(text):
            n = text.count("\n", 0, m.start()) + 1
            if CODE_LINE.match(lines[n - 1]):
                continue
            if not clears.fullmatch(m.group(1).strip()):
                out.append((p, n, lines[n - 1].strip()[:100]))
    return out


def rule_no_script_tag_filter(ctx):
    """`| script_tag` emits a classic parser-blocking <script src>, mid-<body> in a section, and
    double-loads anything the layout already loads deferred. Theme-wide on purpose: the offence
    is a property of the rendered document and a vendor file can reintroduce it. `stylesheet_tag`
    is not included; it emits a <link>, which is not parser-blocking script."""
    return grep(ctx["all_liquid"], r"\|\s*script_tag\b")


def rule_no_deprecated_js_api(ctx):
    """Lighthouse Best Practices docks for deprecated APIs and `theme check` never reads JS.
    The bare globals need a left guard: `CSS.escape()` is modern and `\\bescape\\(` matches it."""
    return grep(ctx["js"],
                r"document\.write\s*\("
                r"|(?<![.\w$])(?:unescape|escape|eval)\s*\("
                r"|(?<![.\w$])onunload\b"
                r"|\.substr\s*\("
                r"|new Function\s*\(")


RULES = [
    ("one-h1-per-template", rule_one_h1_source_per_template,
     "a page with zero or two <h1>s; Lighthouse has no H1 audit and theme check has no WCAG coverage"),
    ("heading-skip", rule_heading_skip_within_section,
     "an h1->h3 jump fails axe heading-order wherever the section lands"),
    ("no-onclick", rule_no_onclick,
     "inline handlers are keyboard-invisible and never removed"),
    ("no-faked-button", rule_no_faked_button,
     "role=button on a div gets no keyboard activation for free"),
    ("no-positive-tabindex", rule_no_positive_tabindex,
     "tabindex > 0 rewrites tab order document-wide"),
    ("no-shopify-scheme-in-href", rule_no_shopify_scheme_in_href,
     "shopify:// is a dead link once it reaches the DOM"),
    ("no-innerhtml-injection", rule_no_innerhtml_injection,
     "building markup from data via innerHTML is an injection path"),
    ("no-script-tag-filter", rule_no_script_tag_filter,
     "script_tag is parser-blocking mid-<body> and double-loads a deferred asset"),
    ("no-deprecated-js-api", rule_no_deprecated_js_api,
     "deprecated APIs cost Best Practices points and theme check never reads JS"),
]


def _if_block(body, start):
    """From the `{% if %}` at `start` through its matching `{% endif %}`, nested tags counted."""
    depth = 0
    for m in re.finditer(r"\{%-?\s*(end)?(?:if|unless|case)\b", body[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return body[start:start + m.end()]
    return body[start:]


def _dynamic_tag_keys(markup, body):
    """The settings behind each `<{{ … }}>` tag opened in `markup`: `section.settings.x` directly,
    or a variable that `body` assigns from one."""
    keys = re.findall(r"<\{\{-?\s*section\.settings\.(\w+)\s*-?\}\}", markup)
    for var in re.findall(r"<\{\{-?\s*(\w+)\s*-?\}\}", markup):
        m = re.search(r"assign\s+%s\s*=\s*section\.settings\.(\w+)" % re.escape(var), body)
        if m:
            keys.append(m.group(1))
    return keys


def section_h1_probes():
    """How many <h1> each section or block type emits, by reading its Liquid once.

    Counts literal <h1>, a dynamic tag (`<{{ heading_tag }}>` assigned from a setting, or
    `<{{ section.settings.heading_tag }}>` directly) when the instance sets it to h1, and treats
    the headings inside an `{% if heading != blank %}` block as absent when the setting is empty.
    Also records which types print `page.content` / `article.content` (opaque markup)."""
    probes, opaque = {}, set(CFG["opaque_section_types"])
    for path in walk("sections", "blocks"):
        if not path.endswith(".liquid"):
            continue
        stype = os.path.basename(path)[:-len(".liquid")]
        body = blank_comments(strip_schema(read(path)))
        if re.search(r"\{\{-?\s*(?:page|article)\.content\b", body):
            opaque.add(stype)
        literal = len(re.findall(r"<h1\b", body))
        setting_keys = _dynamic_tag_keys(body, body)
        gate = re.search(r"\{%-?\s*if\s+(?:section\.settings\.)?(heading|title)\s*!=\s*blank", body)
        gated_key = gate.group(1) if gate else None
        gated_body = _if_block(body, gate.start()) if gate else ""
        gated = len(re.findall(r"<h1\b", gated_body))
        gated_setting_keys = _dynamic_tag_keys(gated_body, body)

        def probe(settings, literal=literal, gated=gated, setting_keys=sorted(setting_keys),
                  gated_key=gated_key, gated_setting_keys=gated_setting_keys):
            def is_h1(key):
                return str(settings.get(key) or "").lower() == "h1"
            n = literal + sum(map(is_h1, setting_keys))
            if gated_key and not (settings.get(gated_key) or "").strip():
                n -= gated + sum(map(is_h1, gated_setting_keys))
            return n
        probes[stype] = probe
    return probes, opaque


def main():
    global ROOT, CFG
    opts = parse_args(sys.argv[1:])
    ROOT = os.path.abspath(opts["root"] or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    CFG = load_config(opts["config"] or os.path.join(ROOT, ".github", "theme-rules.json"))

    all_liquid = [p for p in walk("sections", "snippets", "blocks", "layout", "templates",
                                    os.path.join("templates", "customers")) if p.endswith(".liquid")]
    liquid = ours(all_liquid)
    js_candidates = [p for p in walk("assets") if p.endswith(".js")]
    for d in CFG["ours_dirs"]:
        js_candidates += [p for p in walk_tree(d) if p.endswith(".js")]
    templates = [p for p in walk("templates", os.path.join("templates", "customers")) if p.endswith(".json")]
    probes, opaque_types = section_h1_probes()
    ctx = {
        "liquid": liquid,
        "all_liquid": all_liquid,
        "js": ours(js_candidates),
        "templates": templates,
        "section_h1": probes,
        "opaque_types": opaque_types,
        "unjudged": [],
    }
    if not all_liquid or not templates:
        print("assert-a11y-seo: found no theme files under %s -- wrong root?" % ROOT, file=sys.stderr)
        return 2

    known = {(k["rule"], k["path"]): k.get("reason", "") for k in CFG["known"]}
    modes = dict(DEFAULT_CONFIG["rule_modes"])
    modes.update(CFG.get("rule_modes") or {})
    rule_names = {name for name, _fn, _why in RULES}
    for rule, mode in modes.items():
        if rule not in rule_names or mode not in ("off", "warn", "block"):
            print("assert-a11y-seo: rule_modes has %r: %r; rules are %s, modes are off|warn|block"
                  % (rule, mode, ", ".join(sorted(rule_names))), file=sys.stderr)
            return 2
    new, known_seen, warned = [], [], []
    for name, fn, why in RULES:
        mode = modes.get(name, "block")
        if mode == "off":
            continue
        for path, line, detail in fn(ctx):
            where = "%s:%s" % (path, line) if line else path
            row = (name, where, detail, why)
            if (name, path) in known:
                known_seen.append(row)
            elif mode == "warn":
                warned.append(row)
            else:
                new.append(row)

    if known_seen:
        print("assert-a11y-seo: %d known finding(s), not blocking:" % len(known_seen), file=sys.stderr)
        for name, where, detail, _w in known_seen:
            print("    %-26s %s -- %s" % (name, where, detail), file=sys.stderr)
            print("      allowed: %s" % known[(name, where.split(":")[0])], file=sys.stderr)

    if warned:
        # A 50-line warning on every commit teaches people to stop reading the gate. Show a
        # handful by default; --verbose prints the full list for the calibration pass.
        shown = warned if opts["verbose"] else warned[:5]
        print("assert-a11y-seo: %d finding(s) from rules set to WARN in rule_modes (not blocking; "
              "calibrate, move confirmed defects to `known`, then set \"block\"):" % len(warned), file=sys.stderr)
        for name, where, detail, _w in shown:
            print("    %-26s %s -- %s" % (name, where, detail), file=sys.stderr)
        if len(shown) < len(warned):
            print("    ... %d more; run with --verbose for the full list" % (len(warned) - len(shown)), file=sys.stderr)

    if new:
        print("assert-a11y-seo: %d NEW finding(s):" % len(new), file=sys.stderr)
        for name, where, detail, why in new:
            print("  ✗ %s" % where, file=sys.stderr)
            print("      %s -- %s" % (name, detail), file=sys.stderr)
            print("      why it matters: %s" % why, file=sys.stderr)
        return 1

    if opts["verbose"]:
        print("assert-a11y-seo: %d rules, %d own liquid of %d, %d own js, %d templates -- clean"
              % (len(RULES), len(liquid), len(all_liquid), len(ctx["js"]), len(templates)), file=sys.stderr)
        if ctx["unjudged"]:
            print("    %d template(s) not judged for exact H1 count (app block, Admin content or "
                  "per-collection gating): %s" % (len(ctx["unjudged"]),
                  ", ".join(os.path.basename(p) for p in ctx["unjudged"])), file=sys.stderr)
    return 0


if __name__ == "__main__":
    # An uncaught exception would exit 1, which CI reads as findings; a crash is exit 2.
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(2)
