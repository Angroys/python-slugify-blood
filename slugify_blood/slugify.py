from __future__ import annotations

import re
from collections.abc import Iterable
from importlib import import_module
from typing import Literal

from . import _legacy, _native
from ._legacy import smart_truncate

__all__ = ['slugify', 'smart_truncate', 'Backend', 'ReplacementStage', 'Algorithm']

DEFAULT_SEPARATOR = '-'
WORD_JOINERS = frozenset('\u200c\u200d')
COMBINING_MARK_CATEGORIES = frozenset(('Mn', 'Mc'))
Backend = Literal['auto', 'text-unidecode', 'unidecode', 'anyascii']
ReplacementStage = Literal['both', 'pre', 'post']
Algorithm = Literal['legacy', 'modern']

_plain, _pool, _new, _CAP, _DONE = _native.plain, _native.pool, _native.new_buffer, _native.CAP, _native.DONE


def __getattr__(name):
    # Pattern constants of the original; the library does not use them, so build them on demand.
    from html.entities import name2codepoint
    patterns = {
        'CHAR_ENTITY_PATTERN': '&(%s);' % '|'.join(name2codepoint),
        'DECIMAL_PATTERN': r'&#(\d+);',
        'MODERN_HEX_PATTERN': r'&#[xX]([\da-fA-F]+);',
        'QUOTE_PATTERN': "[']+",
        'DISALLOWED_CHARS_PATTERN': '[^-a-zA-Z0-9]+',
        'DISALLOWED_UNICODE_CHARS_PATTERN': r'[\W_]+',
        'DUPLICATE_DASH_PATTERN': '-{2,}',
        'NUMBERS_PATTERN': r'(?<=\d),(?=\d)',
    }
    if name in patterns:
        return re.compile(patterns[name])
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')


def slugify(
    text: str | bytes | bytearray,
    entities: bool = True,
    decimal: bool = True,
    hexadecimal: bool = True,
    max_length: int = 0,
    word_boundary: bool = False,
    separator: str = DEFAULT_SEPARATOR,
    save_order: bool = False,
    stopwords: Iterable[str] = (),
    regex_pattern: re.Pattern[str] | str | None = None,
    lowercase: bool = True,
    replacements: Iterable[Iterable[str]] = (),
    allow_unicode: bool = False,
    *,
    replacement_stage: ReplacementStage = 'both',
    backend: Backend = 'auto',
    algorithm: Algorithm = 'legacy',
) -> str:
    """Make a slug from `text` (str, or UTF-8 bytes whose invalid parts are ignored).

    algorithm: 'legacy' (default) or 'modern', which decodes entities first, treats
    max_length as the length of the final text and checks argument types.
    replacements: (old, new) pairs, applied before and after clean-up unless
    replacement_stage is 'pre' or 'post'. regex_pattern: what to turn into separators.
    backend: how to spell other scripts in ASCII; 'auto' is Unidecode if installed,
    otherwise the built-in text-unidecode table. allow_unicode skips that step.
    """
    if algorithm == 'legacy':
        # ASCII text with nothing special: the library's one-pass route.
        if (type(text) is str and max_length == 0 and type(max_length) is int
                and backend == 'auto' and replacement_stage == 'both'
                and type(separator) is str and len(separator) == 1 and separator < '\x80'
                and not stopwords and not regex_pattern and not replacements
                and text.isascii()):
            size = len(text)
            if size <= _CAP:
                try:
                    buf = _pool.pop()
                except IndexError:
                    buf = _new()
            else:
                buf = _new(size)
            got = _plain(text.encode(), size, 1 if lowercase else 0, ord(separator), buf[0], size)
            result = str(buf[1][:got - _DONE], 'ascii') if got >= _DONE else None
            if size <= _CAP:
                _pool.append(buf)
            if result is not None:
                return result
        return _native.run(
            text, entities, decimal, hexadecimal, max_length, word_boundary, separator, save_order,
            stopwords, regex_pattern, lowercase, replacements, allow_unicode, replacement_stage,
            backend, False, _legacy.import_module)
    if algorithm != 'modern':
        raise ValueError("algorithm must be 'legacy' or 'modern'")
    return _native.run(
        text, entities, decimal, hexadecimal, max_length, word_boundary, separator, save_order,
        stopwords, regex_pattern, lowercase, replacements, allow_unicode, replacement_stage,
        backend, True, import_module)


def _replace_disallowed_unicode(text: str) -> str:
    """The modern Unicode filter alone: `-` for every character that is not part of a word."""
    if text.isascii():
        return re.sub(r'[\W_]+', DEFAULT_SEPARATOR, text)
    return _native.call(_native.encode(text), _native.stages(10, 10))
