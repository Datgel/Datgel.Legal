# Datgel.Legal — the shared legal suite

Datgel Asia Pte. Ltd. publishes several non-geotech apps — Zen Reader, Email Sprucer, and
more to come. They are separate brands on separate domains, but they are **one company with
one set of obligations**, so their legal documents are the *same documents*: the same
governing law, the same liability position, the same statutory rights, the same commitments
about customer data.

This repo is how that is kept true. The documents live **once**, in `clauses/`, written
product-agnostically. A product supplies only what is genuinely its own, **in its own repo**.

```
clauses/                    the eight documents, shared, product-agnostic   (here)
build.py                    render a product directory, or --check           (here)
test_legal_suite.py         the guards, run against any product directory     (here)
pin_status.py               CI: is a product repo's pin of this repo current? (here)
fixtures/products/example/  a stub product so this repo's own CI renders every clause

<product repo>/tools/legal-suite/products/<slug>/   (in each PRODUCT repo, not here)
  product.json              names, addresses, effective date, liability floor, output dir …
  chrome.html               the brand's page shell ({{BODY}} is spliced into it)
  blocks/*.html             the product-specific passages the clauses call for
```

## Consumers (ZR-2555)

| Product | Repo | Pinned at | Product dir | Output |
|---|---|---|---|---|
| Zen Reader | `Datgel/Zen-Reader` | `external/Datgel.Legal` (submodule) | `tools/legal-suite/products/zen-reader` | `website/{privacy-policy,terms-of-use,…}/` |
| Email Sprucer | `Datgel/EmailSprucer` | `external/Datgel.Legal` (submodule) | `tools/legal-suite/products/email-sprucer` | `website/legal/` |

Each product repo's CI checks out the pin (this repo is private: a read-only deploy key per
consumer, from BWS), runs `build.py --check` + `test_legal_suite.py` against its own product
directory, and runs `pin_status.py`, which **fails when the pin is not this repo's `main`**.

## Rendering (from the product repo's root)

```bash
python external/Datgel.Legal/build.py tools/legal-suite/products/email-sprucer            # write the pages
python external/Datgel.Legal/build.py tools/legal-suite/products/email-sprucer --check    # CI: fail if stale
LEGAL_PRODUCTS=tools/legal-suite/products python -m unittest discover -s external/Datgel.Legal -t external/Datgel.Legal -v
python external/Datgel.Legal/pin_status.py external/Datgel.Legal                          # CI: pin current?
```

`product.json` paths (`output`, `site_root`) are relative to the root of the repo that holds
the product directory (found by walking up to `.git`; `LEGAL_REPO_ROOT` overrides).

## Changing a clause

1. PR here (CI renders the fixture and runs the guards); squash-merge.
2. In **every** consumer: bump the submodule to `main`, re-render, commit the submodule and the
   pages in one PR. Their pin check goes red until this is done — that is the point.
3. Zen Reader acceptance is versioned: a change to its Privacy Policy or Terms needs a new
   dated ZR revision (see the last section).

## The two rules that matter

**The rendered pages are committed, and a test asserts they match.** The website deploy is a
plain directory upload with no build step, so the clause set and the pages are two copies of
the same fact — the same arrangement as `website/_redirects` and `scripts/ci/short_links.py`,
for the same reason. Both failure directions are silent: a clause edited but not re-rendered
publishes nothing while *looking* like a policy change, and a page hand-edited under
`website/legal/` is reverted by the next render, with no conflict to notice. So never edit
a rendered page by hand — edit the clause or the block and re-render.

**An unresolved placeholder is an error, not an empty string.** `build.py` raises if a clause
asks for a `{{BLOCK:…}}` or `{{VAR}}` the product does not define. A privacy policy with a
hole where the product's own data section should be is exactly the kind of failure that
publishes successfully and is found later by a regulator.

## Adding a product

Create `products/<slug>/` with `product.json`, `chrome.html` and a `blocks/` file for every
block the clauses reference — `build.py` will tell you which are missing, one at a time — then
run it. **Nothing in `clauses/` should need to change.** If it does, the change belongs to
every product, which is the whole point: edit the clause, re-render every product, and they
stay aligned.

The eight documents are Legal (index), Privacy Policy, Terms of Use, EULA, Acceptable Use,
Disclaimer, Refund & Cancellation, and Right of Withdrawal.

## Adding a product

Create `tools/legal-suite/products/<slug>/` **in the product's repo** with `product.json`,
`chrome.html` and a `blocks/` file for every block the clauses reference — `build.py` will tell
you which are missing, one at a time — pin this repo as a submodule, then run it. **Nothing in
`clauses/` should need to change.** If it does, the change belongs to every product, which is
the whole point: edit the clause here, re-render every product, and they stay aligned. Add the
product to the Consumers table above.

The eight documents are Legal (index), Privacy Policy, Terms of Use, EULA, Acceptable Use,
Disclaimer, Refund & Cancellation, and Right of Withdrawal.

## One set for Zen Reader and Email Sprucer? (ES-230, 2026-11-16)

**Recommendation: one set — a shared core in `clauses/`, with per-app blocks.** That is the
shape this suite has. The two apps are
different kinds of product, but the differences sit in a handful of sections, not across the
documents.

| Shared core (`clauses/`) — one wording for every app | Per-app (`products/<slug>/blocks/`) — and why it must differ |
|---|---|
| Publisher, UEN, address, contacts (vars) | **Audience and eligibility** (`terms-eligibility`): ES is adults/business, individuals or organisations; ZR is adult-managed families with child readers (guardian consent, COPPA/GDPR-K) |
| Governing law (Singapore), jurisdiction, CISG exclusion | **What the app does and what it processes** (`terms-service`, `privacy-*`): ES is mailbox metadata, local-first, opt-in AI; ZR is recordings, scans and children's data |
| Liability cap and floor, indemnity, disclaimers of warranty | **Billing model** (`terms-billing`, `refunds-renewal`): ES is Airwallex direct, USD 50/user/year auto-renew, quotes, Microsoft marketplace; ZR is Airwallex plus Apple/Google in-app purchase |
| Accounts, IP, termination and data-return, changes clause | **Store terms** (vars `STORE`, `STORE_PROVIDER`): ES is Microsoft; ZR needs the Apple/Google third-party-beneficiary wording (two stores, not one) |
| Statutory consumer rights, 14-day guarantee, withdrawal | **Seats and organisations**: ES has 10Duke org licenses and seats; ZR has families and roles |
| **Other Datgel group agreements** (Terms §17, EULA §14) | **The geotech-EULA overlap** (`terms-other-agreements`): only ES is likely to be bought by a Datgel Pty Ltd geotech customer, and only ES shares that customer's sign-in (10Duke `id.datgel.com`) |

## Zen Reader onboarded (ZR-2437, 2026-12-17)

Zen Reader now renders all eight documents from this directory:

```bash
python external/Datgel.Legal/build.py tools/legal-suite/products/zen-reader   # writes website/{privacy-policy,terms-of-use,eula,
                                                 #   refund-policy,withdraw,acceptable-use,disclaimer,legal}/
python scripts/ci/asc_eula.py --build            # the App Store EULA text is derived from the EULA page
```

What `build.py` gained for it, all opt-in per product (Email Sprucer's output is unchanged
by them):

- `"documents"` in `product.json`: each document's URL path and title (ZR keeps its existing
  `/privacy-policy/`, `/terms-of-use/` … URLs). Clauses link with `{{URL_<NAME>}}`
  (`{{URL_PRIVACY}}`, `{{URL_ACCEPTABLE_USE}}`, `{{URL_INDEX}}` …), never a literal path.
- `"site_root"`, `"title_in_chrome"` (the brand shell prints the `<h1>`), `"page_vars"`
  (per-document overrides, e.g. the withdrawal page's script), `"must_contain"` (text a
  product's pages must keep — anchors the app and other pages link to).
- More block hooks in the clauses (terms §3–4, privacy controller / product sections / legal
  bases / rights / what's-new, refunds cancel / reminders / request, withdrawal how / form /
  effect, EULA store scope, index hooks) and store variables (`STORE_TERM`, `STORE_KIND` …).

(Until ZR-2555 this directory was vendored identically in both product repos and every clause
change needed paired PRs; it now lives once, here.)

Zen Reader acceptance is versioned by effective date (`ZenReader.Core/Legal/LegalDocuments.cs`,
`supabase/functions/_shared/legal.ts`, the `legal_document_revisions` ledger), so a clause
change that alters Zen Reader's Privacy Policy or Terms needs a new dated ZR revision — see
`docs/claude/deploy-runbook.md` (ZR-2437) for the pattern.

> **No lawyer reviews these documents.** Datgel drafts and publishes them itself (Phil,
> 2026-12-17, ZR-2437; ZR-217 cancelled). Never add a "reviewed by counsel" claim
> (test_legal_suite.py fails one).
