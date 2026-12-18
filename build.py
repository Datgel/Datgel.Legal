#!/usr/bin/env python3
"""Render a product's legal suite from the SHARED clause set.

Datgel Asia Pte. Ltd. publishes several non-geotech consumer/B2B apps (Zen Reader,
Email Sprucer, and more to come). They are separate brands on separate domains, but
they are one company with one set of obligations, so their legal documents should be
the SAME documents -- not eight pages per product that drift apart the moment one of
them is edited.

So the documents live once, in `clauses/`, written product-agnostically. A product
supplies only what is genuinely its own: its chrome, its names and addresses, and a
handful of named BLOCKS describing what that particular app does. Everything a
lawyer would care about -- governing law, liability, indemnity, statutory rights,
withdrawal, IP, termination -- is shared text that no product can fork by accident.

    python <suite>/build.py <product-dir>            # write the pages
    python <suite>/build.py <product-dir> --check    # exit 1 if the committed pages differ

<suite> is wherever the consuming repo pins Datgel/Datgel.Legal (a submodule, e.g.
external/Datgel.Legal); <product-dir> is that repo's own products/<slug>/ folder
(e.g. tools/legal-suite/products/zen-reader). The product directory lives in the
PRODUCT repo, never here: this repo holds only what every product shares.

`--check` is what CI runs. The rendered pages ARE committed (the deploy is a plain
directory upload with no build step), so the generator and its output are two copies
of the same fact; the check is what stops them separating. Same arrangement, and the
same reasoning, as website/_redirects and scripts/ci/short_links.py.

Adding a product: create a product directory (in the product's own repo) with product.json, chrome.html and any
blocks/ the clauses reference, then run this. Nothing in clauses/ should need to
change -- if it does, the change belongs to every product, which is the point.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent

# The eight documents, in the order they appear on the index page. This is the DEFAULT
# layout -- every document under one /legal/ folder, "" being the index itself. A
# product whose pages already live at other URLs (Zen Reader publishes /privacy-policy/,
# /terms-of-use/ ... at the site root) lists its own in product.json "documents"; the
# names and titles stay the same, only the URL segment differs.
DOCUMENTS = [
    ("",                "index",           "Legal"),
    ("privacy/",        "privacy",         "Privacy Policy"),
    ("terms/",          "terms",           "Terms of Use"),
    ("eula/",           "eula",            "End-User License Agreement"),
    ("acceptable-use/", "acceptable-use",  "Acceptable Use Policy"),
    ("disclaimer/",     "disclaimer",      "Disclaimer"),
    ("refunds/",        "refunds",         "Refund &amp; Cancellation Policy"),
    ("withdrawal/",     "withdrawal",      "Right of Withdrawal"),
]

PLACEHOLDER = re.compile(r"\{\{([A-Z_]+|BLOCK:[a-z0-9-]+)\}\}")


class Unresolved(Exception):
    """A clause referenced something the product did not supply.

    Raised rather than rendered empty: a privacy policy with a hole where the
    product's own data section should be is exactly the kind of failure that
    publishes successfully and is found by a regulator.
    """


def repo_root(pdir: pathlib.Path) -> pathlib.Path:
    """The root of the repo that OWNS the product directory.

    product.json paths ("output", "site_root") are relative to it. Found by walking up to
    the first directory holding a .git entry (a directory in a clone, a file in a worktree
    or submodule); LEGAL_REPO_ROOT overrides it for a tree with no .git at all.
    """
    override = os.environ.get("LEGAL_REPO_ROOT")
    if override:
        return pathlib.Path(override).resolve()
    for d in [pdir, *pdir.parents]:
        if (d / ".git").exists():
            return d
    raise SystemExit(f"no repo root above {pdir} (no .git found; set LEGAL_REPO_ROOT)")


def load(product_dir: str | os.PathLike) -> tuple[dict, pathlib.Path]:
    pdir = pathlib.Path(product_dir).resolve()
    if not (pdir / "product.json").is_file():
        raise SystemExit(f"no such product: {product_dir} (no product.json in {pdir})")
    return json.loads((pdir / "product.json").read_text(encoding="utf-8")), pdir


def resolve(text: str, vars_: dict, pdir: pathlib.Path, where: str) -> str:
    """Substitute {{VAR}} and {{BLOCK:name}} until nothing is left.

    Blocks may themselves contain variables, so this loops rather than doing a
    single pass; the iteration cap turns a block that includes itself into an
    error instead of a hang.
    """
    for _ in range(10):
        found = PLACEHOLDER.findall(text)
        if not found:
            return text
        for name in found:
            if name.startswith("BLOCK:"):
                f = pdir / "blocks" / f"{name[6:]}.html"
                if not f.is_file():
                    raise Unresolved(f"{where}: no block {name[6:]!r} for this product ({f})")
                value = f.read_text(encoding="utf-8").strip()
            else:
                if name not in vars_:
                    raise Unresolved(f"{where}: no value for {{{{{name}}}}}")
                value = str(vars_[name])
            text = text.replace("{{" + name + "}}", value)
    raise Unresolved(f"{where}: placeholders still unresolved after 10 passes (a block including itself?)")


def documents(product: dict) -> list[tuple[str, str, str]]:
    """The product's (url, name, title) list -- its own, or the default /legal/ layout."""
    own = product.get("documents")
    if own is None:
        return list(DOCUMENTS)
    known = {name for _, name, _ in DOCUMENTS}
    out = []
    for d in own:
        if d["name"] not in known:
            raise SystemExit(f"unknown document {d['name']!r} (known: {sorted(known)})")
        out.append((d["url"], d["name"], d["title"]))
    return out


def url_vars(product: dict, docs: list[tuple[str, str, str]], repo: pathlib.Path) -> dict[str, str]:
    """{{URL_PRIVACY}}, {{URL_TERMS}} ... -- the site path of every document.

    The clauses link to each other through these, never through a literal path, so the
    same clause renders correct links whether a product keeps its documents under
    /legal/ or at the site root. A clause that links to a document the product does
    not publish fails the render (Unresolved), which is the point.
    """
    site_root = repo / product.get("site_root", "website")
    base = (repo / product["output"]).relative_to(site_root).as_posix()
    base = "" if base == "." else base + "/"
    return {
        "URL_" + name.upper().replace("-", "_"): "/" + base + url
        for url, name, _ in docs
    }


def output_root(product: dict, pdir: pathlib.Path) -> pathlib.Path:
    return repo_root(pdir) / product["output"]


def render(product_dir: str | os.PathLike) -> dict[pathlib.Path, str]:
    product, pdir = load(product_dir)
    slug = pdir.name
    repo = repo_root(pdir)
    docs = documents(product)
    vars_ = dict(product["vars"])
    vars_.update(url_vars(product, docs, repo))
    chrome = (pdir / "chrome.html").read_text(encoding="utf-8")
    out_root = repo / product["output"]

    pages: dict[pathlib.Path, str] = {}
    for url, name, title in docs:
        body = (HERE / "clauses" / f"{name}.html").read_text(encoding="utf-8")
        if product.get("title_in_chrome"):
            # The product's chrome prints the title itself (Zen Reader's page hero), so the
            # clause's own <h1> would be a second one on the page. Only the first line that
            # is exactly an <h1> goes -- a clause without one is left alone.
            body = re.sub(r"\A\s*<h1>[^<]*</h1>\n", "", body, count=1)
        page_vars = dict(vars_, TITLE=title, SLUG=url, DESCRIPTION=product["descriptions"][name])
        page_vars["PATH"] = vars_["URL_" + name.upper().replace("-", "_")]
        # Per-page extras (a page-specific stylesheet or script in the chrome, say).
        page_vars.update(product.get("page_vars", {}).get(name, {}))
        body = resolve(body, page_vars, pdir, f"{slug}/{name}")
        html = resolve(chrome.replace("{{BODY}}", body), page_vars, pdir, f"{slug}/{name} chrome")
        pages[out_root / url / "index.html"] = html
    return pages


def render_command(product_dir: str | os.PathLike) -> str:
    """The command that re-renders this product, as a person in its repo would type it."""
    pdir = pathlib.Path(product_dir).resolve()
    repo = repo_root(pdir)
    def rel(p: pathlib.Path) -> str:
        try:
            return p.relative_to(repo).as_posix()
        except ValueError:
            return p.as_posix()
    return f"{rel(HERE / 'build.py')} {rel(pdir)}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("product", help="the product directory (holds product.json, chrome.html, blocks/)")
    ap.add_argument("--check", action="store_true", help="verify the committed pages match; write nothing")
    args = ap.parse_args()

    pages = render(args.product)
    repo = repo_root(pathlib.Path(args.product).resolve())

    if args.check:
        stale = []
        for path, html in sorted(pages.items()):
            rel = path.relative_to(repo)
            if not path.is_file():
                stale.append(f"{rel}: missing")
            elif path.read_text(encoding="utf-8") != html:
                stale.append(f"{rel}: differs from the clause set")
        if stale:
            print(f"Legal pages are out of date. Run:  python {render_command(args.product)}\n",
                  file=sys.stderr)
            for s in stale:
                print(f"  {s}", file=sys.stderr)
            return 1
        print(f"{len(pages)} legal pages match the clause set.")
        return 0

    for path, html in sorted(pages.items()):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")
        print(f"{path.relative_to(repo)}  ({len(html):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
