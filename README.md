# python-slugify-blood: a python-slugify alternative in Blood for slugifying text in Python

python-slugify-blood is an independent port of [python-slugify](https://github.com/un33k/python-slugify) 9.2.1 rebuilt in [Blood](https://github.com/anomalyco/blood) with a thin Python ctypes wrapper. It converts text into slugs with the same functions, arguments, defaults, results, and errors, and takes the place of `slugify` once installed. It is for Python users on Apple silicon Macs (macOS 15 or later) who want faster text slugification without changing existing `import slugify` code. It is not affiliated with python-slugify and currently ships only a macOS arm64 library.

```python
from slugify_blood import slugify
slugify("C'est déjà l'été.")   # c-est-deja-l-ete
```

Part of [Mac on Blood](https://github.com/Angroys/mac-on-blood), a collection of open source tools and Python libraries rebuilt in Blood.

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

## Questions

### Can python-slugify-blood replace python-slugify?

On macOS 15 or later with Apple silicon, it replaces `import slugify` with the same public functions, defaults, and errors, and passed 140 of 141 of the original's tests on Python 3.13. However, it only builds a macOS arm64 library, uses Unicode 17.0 for `allow_unicode` on all Python versions, refuses `bytes` in `smart_truncate` with a TypeError, and omits private helpers except `_replace_disallowed_unicode`.

### How fast is python-slugify-blood compared to python-slugify?

In benchmarks measured by this project on Python 3.15.2 on Apple silicon, 10,000 English titles took 9.3 ms versus 51.8 ms for python-slugify, and one 1 MB English text took 0.7 ms versus 33.6 ms. Some cases are slower or close, such as 10,000 titles with a custom `regex_pattern`, which took 55.8 ms versus 54.0 ms because Python's `re` module still runs custom patterns.

### How do I install python-slugify-blood or switch back to python-slugify?

Download the macOS arm64 wheel from the latest release and install it with `pip install`, with no compiler or Blood installation needed. You can fall back to the original for one run by setting `BLOOD_OFF=slugify`, or restore it with `pip uninstall python-slugify-blood`.
