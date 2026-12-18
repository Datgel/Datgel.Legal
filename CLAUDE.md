# Datgel.Legal â€” CLAUDE.md

The shared legal clause set for Datgel Asia Pte. Ltd.'s non-geotech apps (Zen Reader, Email
Sprucer). Extracted from the copies vendored in both product repos by ZR-2555 (Email Sprucer
side: ES-440). Read `README.md` first; it is short.

## Standing rules

- **This repo holds only what every product shares**: `clauses/`, `build.py`,
  `test_legal_suite.py`, `pin_status.py`. A product's `product.json`, `chrome.html` and
  `blocks/` live in that product's repo (`tools/legal-suite/products/<slug>/`). Never copy a
  real product directory in here; `fixtures/products/example` is a stub for this repo's CI.
- **A clause change is a change to every product.** After it merges, each consumer bumps its
  submodule (`external/Datgel.Legal`) to `main` and re-renders in one PR. Their CI's
  `pin_status.py` fails until it does. Zen Reader also needs a new dated legal revision when
  its Privacy Policy or Terms change (Zen-Reader `docs/claude/deploy-runbook.md`, ZR-2437).
- **build.py must stay backwards-compatible in its OUTPUT**: a refactor that changes a byte of
  any product's render shows up as a red `--check` in that product's repo, not here. Before
  merging an engine change, render both products (check them out) and confirm `--check` passes.
- **Never add a "reviewed by counsel/lawyer" claim** â€” Datgel drafts these itself (ZR-217
  cancelled; a guard fails it).
- An unresolved `{{VAR}}`/`{{BLOCK:â€¦}}` is an error by design; never make it render empty.
- **Public repo, on purpose (ZR-2555).** Everything here is published anyway (the rendered
  pages are on zenreader.co and emailsprucer.co). A private repo would need a credential in
  each consumer's pull-request CI, and Zen-Reader's ZR-1804 rule (`check_pr_secrets.py`)
  forbids any secret in a PR job that checks out the PR's tree. So: **never commit anything
  here that is not fit to publish** â€” no product drafts, no unreleased plans, no credentials.

## Git

Default branch `main`, squash-merge only, required check `Legal suite tests`. Branch
`feature/<JIRA-KEY>-summary`; PR title `<KEY> <summary>`; arm `gh pr merge --squash --auto`.
Jira: the product the change is for (`ZR`, `ES`), or `COM` if it is for every product.

## Commands

```bash
python build.py fixtures/products/example --check
python -m unittest test_legal_suite -v
```
