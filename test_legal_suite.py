"""Guards for the shared legal suite (ES-75, ZR-2437).

The rendered pages are committed, because each website deploy is a plain directory upload
with no build step. That makes the clause set and the pages two copies of the same fact, and
both failure directions are silent:

  * a clause edited but not re-rendered publishes nothing -- the site keeps serving the
    old text, and the commit looks like it changed the policy; and
  * a rendered page hand-edited is silently reverted by the next render, so a correction
    someone made to a *legal document* disappears without a conflict.

So: the pages must match a fresh render, and there must be nothing left to resolve.

This file lives once, in Datgel/Datgel.Legal (ZR-2555), and every product repo runs it
against its OWN product directories, named by LEGAL_PRODUCTS (os.pathsep-separated; each
entry is a product directory or a directory of them, relative to the working directory):

    LEGAL_PRODUCTS=tools/legal-suite/products \
        python -m unittest discover -s external/Datgel.Legal -t external/Datgel.Legal -v

Unset, it checks this repo's fixtures/products/ (the suite's own CI).
"""
from __future__ import annotations

import os
import pathlib
import re
import unittest

import build

HERE = pathlib.Path(__file__).resolve().parent


def product_dirs() -> list[pathlib.Path]:
    roots = os.environ.get("LEGAL_PRODUCTS") or str(HERE / "fixtures" / "products")
    out: list[pathlib.Path] = []
    for entry in filter(None, roots.split(os.pathsep)):
        p = pathlib.Path(entry).resolve()
        if (p / "product.json").is_file():
            out.append(p)
        elif p.is_dir():
            out.extend(sorted(d for d in p.iterdir() if (d / "product.json").is_file()))
        else:
            raise SystemExit(f"LEGAL_PRODUCTS entry {entry!r} is not a directory")
    return out


# Product directories (absolute). subTest labels use the directory name (the slug).
PRODUCTS = product_dirs()


def pages(product: pathlib.Path) -> dict[str, str]:
    """Document name -> rendered HTML."""
    prod, pdir = build.load(product)
    rendered = build.render(product)
    out_root = build.output_root(prod, pdir)
    return {name: rendered[out_root / url / "index.html"] for url, name, _ in build.documents(prod)}


class TestThereIsAProduct(unittest.TestCase):
    def test_at_least_one_product(self):
        self.assertTrue(PRODUCTS, "no product.json found under LEGAL_PRODUCTS (or fixtures/products)")


class TestRenderedPagesAreCurrent(unittest.TestCase):
    def test_committed_pages_match_the_clause_set(self):
        for product in PRODUCTS:
            repo = build.repo_root(product)
            for path, html in sorted(build.render(product).items()):
                rel = path.relative_to(repo)
                with self.subTest(product=product.name, page=str(rel)):
                    self.assertTrue(path.is_file(), f"{rel} has not been rendered")
                    self.assertEqual(
                        path.read_text(encoding="utf-8"),
                        html,
                        f"{rel} differs from the clause set. Run:\n"
                        f"    python {build.render_command(product)}",
                    )


class TestNothingUnresolved(unittest.TestCase):
    def test_no_placeholder_survives_into_a_published_page(self):
        """A {{VAR}} that reached the page is a hole in a legal document.

        build.py raises on an unknown placeholder, so this catches the other
        direction: a literal that merely LOOKS like one, or a stray brace pair
        typed into a clause.
        """
        for product in PRODUCTS:
            for name, html in pages(product).items():
                leftover = re.findall(r"\{\{[^}]*\}\}", html)
                with self.subTest(product=product.name, page=name):
                    self.assertEqual([], leftover, f"unresolved in {name}: {leftover}")

    def test_no_draft_markers_survive(self):
        """The source drafts carried a 'pending legal review' banner and bracketed
        placeholders. Publishing either would be worse than publishing nothing."""
        banned = ["pending legal review", "DRAFT", "TODO", "[UEN]", "[date]", "[registered office"]
        for product in PRODUCTS:
            for name, html in pages(product).items():
                for marker in banned:
                    with self.subTest(product=product.name, page=name, marker=marker):
                        self.assertNotIn(marker, html)

    def test_no_claim_of_legal_review(self):
        """ZR-217 was cancelled: Datgel drafts and publishes these documents itself
        (Phil, 2026-12-17). A page must never imply a lawyer reviewed it."""
        pattern = re.compile(r"(lawyer|counsel|solicitor|attorney)[- ](reviewed|approved|checked)", re.I)
        for product in PRODUCTS:
            for name, html in pages(product).items():
                with self.subTest(product=product.name, page=name):
                    self.assertIsNone(pattern.search(html))


class TestEveryDocumentIsReachable(unittest.TestCase):
    def test_index_links_every_document(self):
        for product in PRODUCTS:
            prod, _ = build.load(product)
            docs = build.documents(prod)
            urls = build.url_vars(prod, docs, build.repo_root(product))
            if not any(name == "index" for _, name, _ in docs):
                continue
            index = pages(product)["index"]
            for _, name, _ in docs:
                if name == "index":
                    continue
                with self.subTest(product=product.name, document=name):
                    href = urls["URL_" + name.upper().replace("-", "_")]
                    self.assertIn(f'href="{href}"', index)

    def test_every_document_carries_the_company_and_a_contact(self):
        for product in PRODUCTS:
            prod, _ = build.load(product)
            uen = prod["vars"]["UEN"]
            for name, html in pages(product).items():
                with self.subTest(product=product.name, page=name):
                    self.assertIn(uen, html)
                    self.assertRegex(html, r"mailto:[a-z]+@")


class TestOtherDatgelAgreements(unittest.TestCase):
    """ES-230: a customer can hold a Datgel Pty Ltd geotech licence AND buy a Datgel Asia
    product. The Terms must say which agreement governs, that neither modifies the other,
    and that billing is separate -- and the EULA must point at it. A refactor that drops
    the section publishes cleanly, so pin it."""

    def test_terms_carry_the_other_agreements_section(self):
        for product in PRODUCTS:
            terms = pages(product)["terms"]
            for phrase in ['id="other-agreements"', "Datgel group", "Neither agreement changes the other",
                           "Separate billing", "prevail for the Service"]:
                with self.subTest(product=product.name, phrase=phrase):
                    self.assertIn(phrase, terms)

    def test_eula_points_at_it(self):
        for product in PRODUCTS:
            prod, _ = build.load(product)
            urls = build.url_vars(prod, build.documents(prod), build.repo_root(product))
            with self.subTest(product=product.name):
                self.assertIn(f'href="{urls["URL_TERMS"]}#other-agreements"', pages(product)["eula"])

    def test_short_name_is_not_the_bare_group_name(self):
        """'Datgel' alone is also Datgel Pty Ltd's name; defining the contracting party
        as plain 'Datgel' blurs exactly the line the section above draws."""
        for product in PRODUCTS:
            prod, _ = build.load(product)
            with self.subTest(product=product.name):
                self.assertNotEqual("Datgel", prod["vars"]["COMPANY_SHORT"])


class TestProductPins(unittest.TestCase):
    """product.json "must_contain": text a product's pages must keep -- anchors other pages
    and the app link to, a section another guard depends on. Dropping one renders cleanly."""

    def test_must_contain(self):
        for product in PRODUCTS:
            prod, _ = build.load(product)
            rendered = pages(product)
            for name, phrases in prod.get("must_contain", {}).items():
                text = re.sub(r"\s+", " ", rendered[name])
                for phrase in phrases:
                    with self.subTest(product=product.name, page=name, phrase=phrase):
                        self.assertIn(phrase, text)


class TestConsumerProtections(unittest.TestCase):
    """ZR-2437 self-review: the liability cap must state the carve-outs a consumer cannot
    lose, and the EULA must keep the app-store clause that makes it usable on the App Store."""

    def test_liability_carve_outs(self):
        for product in PRODUCTS:
            terms = re.sub(r"\s+", " ", pages(product)["terms"])
            for phrase in ["death or personal injury", "fraud", "Consumer Protection (Fair Trading) Act"]:
                with self.subTest(product=product.name, phrase=phrase):
                    self.assertIn(phrase, terms)

    def test_store_third_party_beneficiary(self):
        for product in PRODUCTS:
            eula = re.sub(r"\s+", " ", pages(product)["eula"])
            with self.subTest(product=product.name):
                self.assertIn("third-party beneficiaries", eula)


if __name__ == "__main__":
    unittest.main()
