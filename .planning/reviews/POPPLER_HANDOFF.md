# Session handoff — 2026-12-27

PRs #67 through #70 merged into master in order. The resulting master commit
8e46f1b contains the extension architecture and domain kits. Two independent
branches start there. Neither needs the other to build or test.

## Ready for review

- [Showcase PR #71](https://github.com/bsommers/diagrams-as-code/pull/71)
  on `docs/domain-showcase` at 044cf1c updates both READMEs and the Pages landing
  page. Chrome previews passed at widths 320, 390, 930 and 1240. All ten checks
  passed on macOS and Monster. The site publishes from master under docs.
- [Poppler branch](https://github.com/bsommers/diagrams-as-code/tree/test/poppler-coverage)
  adds strict raster verification, six schematic comparisons, two missing-tool
  tests, CI setup for Python 3.13, developer instructions and agent guidance.
  No new runtime dependencies. Poppler 26.12.0 was installed locally via
  Homebrew. Monster already had 26.01.0.

## Verified before adding this handoff

All ten checks passed with DAC_REQUIRE_POPPLER=1 on both systems for tree
deddbb4b150b6ba50da16a7b78d65b27f188d0da. Monster passed 2,519 tests.
macOS passed 2,518 and skipped only the Linux MCP address-space test.
Both emitted the expected unroutable-edge warning. All 17 comparisons and
the missing-shape control passed. Earlier reports calling all 13 macOS skips
Poppler-related were off by one. Only 12 needed Poppler.

## Resume

1. Run `git fetch origin` and `gh pr list`. Check each PR's status and CI.
   Keep reviews independent. Merge only when authorized.
2. To reproduce, use `uv sync`, check `pdftoppm -v`, then run
   `DAC_REQUIRE_POPPLER=1 uv run python tools/verify.py --json` on the branch
   being reviewed. See [development](../../docs/development.md#strict-pdf-verification).
   Linux tests run on bill@monster from a clean snapshot.
3. After the showcase merges, check the [live site](https://bsommers.github.io/diagrams-as-code/)
   for all three featured controls and their source links. After the Poppler
   change merges, verify the combined master tree on both platforms.
4. Preserve local untracked output/ and .planning/reviews/ARCHITECTURE_REVIEW_PLAN.md.
   Neither was included in these changes.
