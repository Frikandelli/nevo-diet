# nevo-diet (public release)

Claude is the sole maintainer (standard: ~/claude-workspace/claude-home/REPO-STANDARD.md).
The cheapest diet that meets every Dutch nutrient norm: a linear program on NEVO 2025 and real
supermarket prices, with a local Streamlit app. **This repo is public.**

## Read first

- Development happens in the private repo Frikandelli/nevo-diet-private (its `CLAUDE.md` and
  `PLAN.md` hold the rules and every decision). This repo is the public release of it, without
  the NEVO data files, which only RIVM may hand out (`NOTICE.md`).
- Here: `README.md` (users), `DESIGN.md` (how the model and app work), `SOURCES.md` (where the
  limits come from), `FINDINGS.md`.

## Run

`./app.sh` (Nix; http://localhost:8501). Without Nix: the venv steps in `README.md`. The app asks
for the NEVO zip on first start.

## Test

`nix-shell --run 'python3 test_app.py'` (about 7 min; needs the NEVO data in `data/nevo/`, which is
gitignored). Add `--quick` for the first section only (about 6 s): the pre-commit hook
`.githooks/pre-commit` runs that, and lets the commit through with a warning when `data/nevo/` is
missing. Enable it once per clone with `git config core.hooksPath .githooks` (`bootstrap.sh` does
it). Run the full test before pushing a change to the app.

## Ship

Don't commit here directly. This repo is published from Frikandelli/nevo-diet-private by its
`publish.py` (its `CLAUDE.md` → Ship): each publish makes `main` that repo's tree without the NEVO
files, `PLAN.md` and the reports, so a commit made here gets overwritten. A fix to the release is
made there (public-only files: its `public/` folder) and published. Each published commit carries
`Source: nevo-diet-private@<sha>`.

## Ask the owner first

- Anything that adds data files, or that touches the licence or the notices (`LICENSE`, `NOTICE.md`).
- Never: the NEVO files, anyone's profile or body data, private paths or notes. This repo is public.

## Keep current

`README.md` with what the app does; `DESIGN.md` when the model changes; `NOTICE.md` when a data
source is added.
