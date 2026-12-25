"""The legacy pipeline as a function of its own, where the original keeps it."""
from __future__ import annotations

import re
from collections.abc import Iterable
from importlib import import_module
from typing import Literal

from . import _native

DEFAULT_SEPARATOR = '-'
Backend = Literal['auto', 'text-unidecode', 'unidecode', 'anyascii']
ReplacementStage = Literal['both', 'pre', 'post']


def smart_truncate(
    string: str,
    max_length: int = 0,
    word_boundary: bool = False,
    separator: str = " ",
    save_order: bool = False,
) -> str:
    """Shorten `string` to `max_length` characters, at a separator if `word_boundary`.

    0 is unlimited and a negative limit counts from the end. Characters of `separator`
    are stripped from both ends. An empty separator with `word_boundary` is a ValueError.
    """
    return _native.truncate(string, max_length, word_boundary, separator, save_order)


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
) -> str:
    """The legacy algorithm."""
    return _native.run(
        text, entities, decimal, hexadecimal, max_length, word_boundary, separator, save_order,
        stopwords, regex_pattern, lowercase, replacements, allow_unicode, replacement_stage,
        backend, False, import_module)
