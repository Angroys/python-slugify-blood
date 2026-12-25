#!/bin/sh
# Runs python-slugify's own tests against slugify_blood. Usage: run_original_suite.sh SDIST_DIR PYTHON
# SDIST_DIR is the unpacked python_slugify-9.2.1 source archive; PYTHON needs pytest and text-unidecode.
set -e
here="$(cd "$(dirname "$0")/.." && pwd)"; sdist="$(cd "$1" && pwd)"; python="$2"
work="$(mktemp -d "$here/.suite.XXXXXX")"
trap 'rm -rf "$work"' EXIT
cp -R "$sdist/tests" "$sdist/tools" "$sdist/README.md" "$sdist/docs" "$work/"
ln -s "$here/slugify_blood" "$work/slugify"
cd "$work"
PYTHONPATH="$work" PYTHONDONTWRITEBYTECODE=1 "$python" -c 'import slugify._native as n; print("testing", n._lib._name.rsplit("/", 1)[1])'
PYTHONPATH="$work" PYTHONDONTWRITEBYTECODE=1 "$python" -m pytest -q -p no:cacheprovider -W error tests
