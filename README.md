# python-slugify-blood

python-slugify 9.2.1 rebuilt in Blood, with a thin Python wrapper (ctypes). Same functions,
arguments, defaults, results and errors; installed, it takes the place of `slugify`.

```python
from slugify_blood import slugify
slugify("C'est déjà l'été.")   # c-est-deja-l-ete
```

## Install

Needs a Mac with Apple silicon, macOS 15 or later. No compiler, no Blood and no setup. Download the `.whl` file from the
[latest release](../../releases/latest), then:

```sh
pip install python_slugify_blood-9.2.1-py3-none-macosx_15_0_arm64.whl
```

Your code stays the same: `import slugify` now uses this version, whether or not the original is installed.

- `BLOOD_OFF=slugify` in the environment uses the original for one run, if it is installed.
- `pip uninstall python-slugify-blood` brings the original back.

The original's own tests, run on the installed package with `import slugify` unchanged: 140 of 141 pass on Python 3.13; the last one is the Unicode difference described below.
In one mixed task with equal results it took 1.12 ms, the original 2.02 ms, with a peak memory of 24 MB against 27 MB
(fastest runs, Python 3.13, M4 Mac). More cases, also slower ones, are under the measurements below.

## Build

Needs Blood 0.0.23 on macOS arm64. `BLOOD=/path/to/blood ./build.sh`

`src/tables.blood` holds Unicode 17.0 data, the version Python 3.15 has. For the same results on
another Python version, run `gen.py` with that Python (it needs text-unidecode 1.3) and rebuild.

## What works

All of it: `slugify` (legacy and modern), `smart_truncate`, `add_uppercase_char`, the replacement
lists, the command line (`python -m slugify_blood`) and the modules `slugify`, `special`,
`_legacy`, `__main__`, `__version__`. The text-unidecode table is built in. As in the original,
Unidecode is used when it is installed, and anyascii when asked for.

Done in Python, not Blood: `regex_pattern` (it takes Python patterns, so Python's `re` runs them),
`add_uppercase_char` (it edits a Python list), the command line, and Unidecode/anyascii themselves.

## What is missing

- With `allow_unicode`, letters come from Unicode 17.0 whatever Python runs it. Python 3.14 and older know fewer
  letters, so there the original drops some of the newest ones that this version keeps.
- `smart_truncate` refuses `bytes` and other non-text with a TypeError; the original happens to
  accept bytes when `word_boundary` is off.
- Private helpers of the original, except `_replace_disallowed_unicode`.
- Only a macOS arm64 library is built.

## Tests

- `tests/run_original_suite.sh SDIST_DIR PYTHON`: the original's own tests, 141 of 141 pass.
- `tests/compare.py [seed [cases]]`: against the original, every result equal (about 900,000 a run).
- `tests/cli.py`: 18 command lines and 3 signatures equal.
- `tests/hostile.py`: garbage bytes, threads and worst cases.

## Measurements

Python 3.15.2, Apple silicon, both packages in one process, medians of 9 runs on a busy machine
(`tests/bench.py`):

| Case | Original, ms | Blood, ms |
|---|---:|---:|
| one 11-letter title x1000 | 1.8 | 0.8 |
| 10,000 English titles | 51.8 | 9.3 |
| 10,000 accented titles, default backend | 374.5 | 320.4 |
| 10,000 accented titles, backend=text-unidecode | 78.0 | 20.3 |
| 10,000 Cyrillic titles, backend=text-unidecode | 59.1 | 22.5 |
| 10,000 Cyrillic titles, allow_unicode | 39.1 | 22.6 |
| 10,000 titles, max_length, stopwords, replacements | 80.8 | 45.8 |
| 10,000 accented titles, algorithm=modern | 81.7 | 28.6 |
| 10,000 titles, own regex_pattern | 54.0 | 55.8 |
| one 1 MB English text | 33.6 | 0.7 |
| one 300,000-letter mixed text | 29.5 | 1.8 |
| one 300,000-letter mixed text, allow_unicode modern | 30.1 | 4.3 |

Peak memory of a process (`tests/memory.py`), one text of 10 million letters: English 51 MB
(original 163 MB), mixed scripts 93 MB (original 347 MB). Just imported: 23 MB (original 26 MB).

With the default backend the original looks for Unidecode on every non-ASCII call. This package
does the same, and that search is most of the time in that row.

## Credit and licences

python-slugify is by Val Neekman (MIT). Its transliteration table comes from text-unidecode by
Mikhail Korobov, after Sean M. Burke's Text::Unidecode (Artistic License or GPL); `gen.py` changed
its layout, not its content. Both licences are in `licenses/`. Character data comes from
the Unicode Character Database (Unicode License, https://www.unicode.org/license.txt).
