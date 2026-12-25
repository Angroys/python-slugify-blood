"""Loads the Blood library and turns Python arguments into its calls."""
import ctypes
import math
import mmap
import operator
import os
import re
import struct
import sys
from importlib import import_module as _real_import

_lib = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libslugblood.dylib'))
_P, _N, _U = ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint64
_run = _lib.slugblood_run
_run.argtypes = [_P, _N, _U, ctypes.c_int64, _P, _N, ctypes.c_void_p, _N]
_run.restype = _U
plain = _lib.slugblood_plain
plain.argtypes = [_P, _N, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, _N]
plain.restype = _U

ENTITIES, DECIMAL, HEX, LOWER, UNICODE, MODERN, WORDS, ORDER = (1 << i for i in range(8))
ASK, NO_SEP, NO_SLICE, NO_EQUAL = (1 << i for i in range(8, 12))
ASK_BACKEND, EMPTY_SEPARATOR, CANNOT_SLICE, NO_SEPARATOR, BAD_OPTIONS = range(1, 6)
DONE = 16
CAP = 1024
_BIG = 1 << 62
_int_digits = getattr(sys, 'get_int_max_str_digits', lambda: 0)

# Spare output buffers. list.pop and list.append are atomic, so threads never share one.
pool = []


def new_buffer(size=CAP):
    # Large buffers are fresh pages, which cost no memory until the library writes to them.
    memory = bytearray(size) if size <= 1 << 16 else mmap.mmap(-1, size)
    return ctypes.addressof(ctypes.c_char.from_buffer(memory)), memoryview(memory), memory


def encode(text):
    try:
        return text.encode()
    except UnicodeEncodeError:
        return text.encode('utf-8', 'surrogatepass')


def _decode(view):
    try:
        return str(view, 'utf-8')
    except UnicodeDecodeError:
        return str(view, 'utf-8', 'surrogatepass')


def call(data, flags, limit=0, options=b''):
    """One library call on encoded text: a str, or one of the codes above as an int."""
    size = len(data) * 2 + 64
    while True:
        if size <= CAP:
            try:
                buf = pool.pop()
            except IndexError:
                buf = new_buffer()
        else:
            buf = new_buffer(size)
        room = len(buf[1])
        got = _run(data, len(data), flags, limit, options, len(options), buf[0], room)
        if got == 0:
            raise RuntimeError('slugify_blood: the library stopped (trap %d)' % _lib.blood_last_trap_code())
        if got == BAD_OPTIONS:
            raise RuntimeError('slugify_blood: malformed options')
        result = got if got < DONE else _decode(buf[1][:got - DONE]) if got - DONE <= room else None
        if room == CAP and len(pool) < 16:
            pool.append(buf)
        if result is not None:
            return result
        size = got - DONE


def _packed(text):
    data = encode(text)
    return struct.pack('<I', len(data)) + data


def pack(separator='-', rules=(), stops=()):
    parts = [_packed(separator), struct.pack('<I', len(rules))]
    for old, new in rules:
        parts += (_packed(old), _packed(new))
    parts.append(struct.pack('<I', len(stops)))
    parts += map(_packed, stops)
    return b''.join(parts)


def stages(first, last):
    return first << 16 | last << 20


def clamp(limit):
    return max(-_BIG, min(_BIG, int(limit)))


def _rules(replacements):
    """The (old, new) pairs, failing the way str.replace does on anything but text."""
    rules = []
    for old, new in replacements:
        if not (isinstance(old, str) and isinstance(new, str)):
            ''.replace(old, new)
        rules.append((old, new))
    return rules


def _backend(backend, load):
    """The backend's function, or None for the built-in text-unidecode table."""
    if backend == 'auto':
        try:
            return load('unidecode').unidecode
        except ModuleNotFoundError as error:
            if error.name != 'unidecode':
                raise
        backend = 'text-unidecode'
    if backend == 'text-unidecode':
        return None if load is _real_import else load('text_unidecode').unidecode
    return getattr(load(backend), backend)


def run(text, entities, decimal, hexadecimal, max_length, word_boundary, separator, save_order,
        stopwords, regex_pattern, lowercase, replacements, allow_unicode, stage, backend, modern, load):
    """Every slugify call that `plain` does not cover, in the order the original evaluates things."""
    if modern:
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError(f'max_length must be an int, not {type(max_length).__name__}')
        if not isinstance(separator, str):
            raise TypeError(f'separator must be str, not {type(separator).__name__}')
    if not isinstance(text, str):
        if not isinstance(text, (bytes, bytearray)):
            raise TypeError(f'text must be str, bytes or bytearray, not {type(text).__name__}')
        text = text.decode('utf-8', 'ignore')
    if stage not in ('both', 'pre', 'post'):
        raise ValueError("replacement_stage must be 'both', 'pre' or 'post'")
    if backend not in ('auto', 'text-unidecode', 'unidecode', 'anyascii'):
        raise ValueError("backend must be 'auto', 'text-unidecode', 'unidecode' or 'anyascii'")

    flags = (ENTITIES * bool(entities) | DECIMAL * bool(decimal) | HEX * bool(hexadecimal)
             | LOWER * bool(lowercase) | UNICODE * bool(allow_unicode) | MODERN * modern
             | WORDS * bool(word_boundary) | ORDER * bool(save_order) | _int_digits() << 32)
    pattern = regex_pattern or None
    if modern and isinstance(pattern, re.Pattern) and pattern.pattern == '':
        pattern = None
    if modern:
        replacements = tuple((old, new) for old, new in replacements) if replacements else ()
    data = encode(text)
    ask = 0 if allow_unicode or backend == 'text-unidecode' and load is _real_import else ASK

    # Plain containers cannot tell when, or how often, they are read: one call does everything,
    # or one on each side of the caller's own regular expression.
    simple = type(max_length) is int and type(separator) is str
    if simple and replacements:
        simple = (stage == 'both' and type(replacements) in (list, tuple)
                  and all(type(r) in (list, tuple) and len(r) == 2 and type(r[0]) is type(r[1]) is str
                          for r in replacements))
    if simple and stopwords:
        simple = (type(stopwords) in (list, tuple, set, frozenset)
                  and all(type(w) is str for w in stopwords))
    found = latin = None
    if simple:
        stops = [w.lower() for w in stopwords] if stopwords and lowercase else stopwords or ()
        options = b'' if separator == '-' and not replacements and not stops else pack(separator, replacements or (), stops)
        limit = clamp(max_length)
        last = 8 if pattern is None else 3
        got = call(data, flags | ask | stages(0, last), limit, options)
        if got == ASK_BACKEND:
            latin, found = _backend(backend, load), True
            if latin is None:
                got = call(data, flags | stages(0, last), limit, options)
        if got != ASK_BACKEND:
            if pattern is None:
                return got
            return call(encode(re.sub(pattern, '-', got)), flags | stages(5, 8), limit, options)

    # Otherwise go step by step, so that iterators, custom objects, other backends and errors
    # behave as they do in the original.
    if replacements and stage != 'post':
        data = encode(call(data, flags | stages(0, 0), 0, pack(rules=_rules(replacements))))
    got = call(data, flags | ask | stages(1, 2))
    if got == ASK_BACKEND:
        if not found:
            latin = _backend(backend, load)
        got = latin(call(data, flags | stages(1, 1))) if latin else call(data, flags | stages(1, 2))
    if pattern is None:
        text = call(encode(got), flags | stages(3, 5))
    else:
        text = re.sub(pattern, '-', call(encode(got), flags | stages(3, 3)))
        text = call(encode(text), flags | stages(5, 5))
    if stopwords:
        if lowercase or modern:
            stops = {w.lower() if lowercase else w for w in stopwords} if modern else [w.lower() for w in stopwords]
            stops = [w for w in stops if isinstance(w, str)]
            if stops:
                text = call(encode(text), flags | stages(6, 6), 0, pack(stops=stops))
        else:
            # The caller's own object answers `in`: a string or an iterator has its own meaning there.
            text = '-'.join([w for w in text.split('-') if w not in stopwords])
    if replacements and stage != 'pre':
        text = call(encode(text), flags | stages(7, 7), 0, pack(rules=_rules(replacements)))
    if modern:
        return call(encode(text), flags | stages(8, 8), clamp(max_length), pack(separator))
    if max_length > 0:
        text = truncate(text, max_length, word_boundary, '-', save_order)
    if separator != '-':
        if not isinstance(separator, str):
            return text.replace('-', separator)
        text = call(encode(text), flags | stages(8, 8), 0, pack(separator))
    return text


def truncate(string, max_length, word_boundary, separator, save_order):
    if not isinstance(string, str):
        string.strip
        raise TypeError(f'slugify_blood.smart_truncate takes str, not {type(string).__name__}')
    flags = stages(9, 9) | WORDS * bool(word_boundary) | ORDER * bool(save_order)
    if separator is None:
        flags |= NO_SEP
    elif not isinstance(separator, str):
        string.strip(separator)
    if not max_length:
        limit = 0
    else:
        try:
            limit = clamp(operator.index(max_length))
        except TypeError:
            0 < max_length  # Raises for anything that has no order with numbers.
            flags |= NO_SLICE
            if max_length == math.inf:
                limit = 0
            elif max_length != max_length or max_length == -math.inf:
                limit = -1
            else:
                limit = math.ceil(max_length)
                if limit != max_length:
                    flags |= NO_EQUAL
                # Zero means "no limit" to the library, but -0.5 is a limit.
                limit = clamp(limit) or -1
    got = call(encode(string), flags, limit, pack(separator or ''))
    if got == EMPTY_SEPARATOR:
        raise ValueError('empty separator')
    if got == CANNOT_SLICE:
        return ''[:max_length]
    if got == NO_SEPARATOR:
        return separator in string
    return got
