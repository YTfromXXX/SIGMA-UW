#!/usr/bin/env bash
# Set up SIGMA-UW. No key is read or written here.
#   bash scripts/bootstrap.sh                  own tools + tests
#   bash scripts/bootstrap.sh --communicate    also fetch COMMUNICATE at the PINNED commit and run its test list
set -euo pipefail
cd "$(dirname "$0")/.."

COMMUNICATE_URL="https://github.com/SUPERGENESIS-xlv/communicate"
COMMUNICATE_SHA="3dd0a5307b72c35165c05122a0aa5d5163437bd9"   # bump on purpose, after reading what changed

WITH_COMMUNICATE=0
for arg in "$@"; do
  case "$arg" in
    --communicate) WITH_COMMUNICATE=1 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

[ -d .venv ] || python3 -m venv .venv
# shellcheck disable=SC1091
. .venv/bin/activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
python -m sigma_uw.data_check
python -m pytest -q -p no:cacheprovider

if [ "$WITH_COMMUNICATE" -eq 1 ]; then
  DIR=vendor/communicate
  if [ ! -d "$DIR/.git" ]; then
    mkdir -p "$DIR"
    git -C "$DIR" init -q
    git -C "$DIR" remote add origin "$COMMUNICATE_URL"
  fi
  if [ "$(git -C "$DIR" rev-parse -q --verify HEAD 2>/dev/null || true)" != "$COMMUNICATE_SHA" ]; then
    GIT_LFS_SKIP_SMUDGE=1 git -C "$DIR" fetch -q --depth 1 origin "$COMMUNICATE_SHA"
    git -C "$DIR" checkout -q --detach FETCH_HEAD
  fi
  [ "$(git -C "$DIR" rev-parse HEAD)" = "$COMMUNICATE_SHA" ] || { echo "COMMUNICATE is not at the pinned commit" >&2; exit 1; }
  python -m pip install --quiet -r "$DIR/requirements-ci.txt"
  # COMMUNICATE's own CI list, run from its root so its relative paths and PYTHONPATH work.
  # One test already fails at the pinned commit, independent of SIGMA-UW: FOLD/src/am.txt is tracked there, but
  # test_transfer_archive_carries_the_fold_files expects tools/make_transfer.sh to leave it out. It is deselected by
  # name so that any OTHER failure still stops the script. Remove the --deselect once COMMUNICATE fixes it.
  ( cd "$DIR" && PYTHONPATH="$PWD" python -m pytest -q -p no:cacheprovider \
      --deselect tests/backend/test_am_files.py::test_transfer_archive_carries_the_fold_files \
      $(grep -v '^#' tests/ci_tests.txt) )
fi
echo "ready."
