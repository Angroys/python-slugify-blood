"""Compares slugify_blood with the original (python-slugify 9.2.1) and prints the counts.

Usage: compare.py [seed [cases]]. Needs python-slugify, and Unidecode/anyascii for those backends.
"""
import os
import random
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import slugify as O
import slugify_blood as B
from slugify.slugify import _replace_disallowed_unicode as o_filter
from slugify_blood.slugify import _replace_disallowed_unicode as b_filter

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
cases = int(sys.argv[2]) if len(sys.argv) > 2 else 60000
R = random.Random(seed)
counts, wrong = {}, 0


def outcome(f, a, k):
    try:
        r = f(*[x() if callable(x) else x for x in a], **{n: x() if callable(x) else x for n, x in k.items()})
        return type(r), r
    except Exception as e:
        return type(e), str(e)


def check(kind, name, a, k):
    global wrong
    x, y = outcome(getattr(O, name), a, k), outcome(getattr(B, name), a, k)
    good, total = counts.get(kind, (0, 0))
    counts[kind] = good + (x == y), total + 1
    if x != y:
        wrong += 1
        if wrong <= 15:
            print('DIFF', kind, name, ascii(a)[:300], ascii(k)[:300], '\n  original', ascii(x)[:300], '\n  blood   ', ascii(y)[:300])


# Every code point, alone and between letters, in both algorithms and both modes.
for c in range(0x110000):
    ch = chr(c)
    if c >= 0x3400 and c % 7 and unicodedata.category(ch) in ('Lo', 'Cn', 'Co'):
        continue
    for k in ({'backend': 'text-unidecode'}, {'allow_unicode': True}, {'allow_unicode': True, 'algorithm': 'modern'},
              {'allow_unicode': True, 'regex_pattern': '~', 'lowercase': bool(c % 3)}):
        check('every character', 'slugify', ('A' + ch + 'Σ1,' + ch,), k)

marks = [chr(c) for c in range(0x110000) if unicodedata.combining(chr(c))]
moving = [chr(c) for c in range(0x110000) if unicodedata.decomposition(chr(c))]
WORDS = ['the', 'Quick', 'fox', "don't", 'Ünïcode', 'Компьютер', '影師嗎', 'नमस्ते', '한국어', 'ΟΔΟΣ', 'İstanbul',
         'straße', '1,234', '1º', 'ﬁn', '½', "''", '--', '_', '&amp;', '&eacute;', '&AMP;', '&nope;', '&#39;',
         '&#x27;', '&#X41;', '&#55296;', '&#1114112;', '&#99999999999999999999;', '&#x110000;', '&#٣٤;', '&#x٣٤;',
         '&#', '&#x;', '&amp;#39;', '\u200d', '\u200c', '\ud800', '\udc00', '\0', '\n', '😀', '\ufe0f', '’', ',', '٣,٤']


def text():
    p = R.random()
    if p < .1:
        return ''.join(R.choice(marks) if R.random() < .7 else R.choice('aeouAΣ가ᄀ\u1161\u11a8') for _ in range(R.randrange(1, 40)))
    if p < .2:
        return ''.join(R.choice(moving) + R.choice(['', R.choice(marks)]) for _ in range(R.randrange(1, 12)))
    if p < .3:
        return ''.join(chr(R.randrange(R.choice([128, 0x250, 0x3000, 0x110000]))) for _ in range(R.randrange(0, 30)))
    if p < .45:
        return ''.join(R.choice("ab1,'- _&#;xX3") for _ in range(R.randrange(0, 25)))
    return R.choice([' ', '', '-', "'"]).join(R.choice(WORDS) for _ in range(R.randrange(0, 8)))


def options():
    k = {}
    def maybe(n, p, f):
        if R.random() < p:
            k[n] = f()
    for n in ('entities', 'decimal', 'hexadecimal', 'word_boundary', 'save_order', 'lowercase', 'allow_unicode'):
        maybe(n, .3, lambda: R.random() < .5)
    maybe('max_length', .5, lambda: R.choice([0, 1, 2, 3, 5, 8, 13, 30, 1000, -1, -4]))
    maybe('separator', .4, lambda: R.choice(['-', '_', '', '::', 'x', 'é', '--', '\ud800', '.']))
    maybe('stopwords', .3, lambda: R.sample(['the', 'fox', 'THE', 'e', 'É', 'a', '1', 'straße', ''], R.randrange(0, 5)))
    maybe('replacements', .3, lambda: [[R.choice(['a', 'e', '', '-', 'the', '|', 'é', "'"]), R.choice(['', 'b', '-', '--x-', 'É', '&#39;'])]
                                       for _ in range(R.randrange(0, 3))])
    maybe('regex_pattern', .15, lambda: R.choice(['', r'[^-a-z0-9_]+', r'\W+', re.compile(''), re.compile('[aeiou]'), 'x*']))
    maybe('algorithm', .5, lambda: R.choice(['legacy', 'modern']))
    maybe('replacement_stage', .3, lambda: R.choice(['both', 'pre', 'post']))
    k['backend'] = R.choice(['text-unidecode'] * 6 + ['auto', 'unidecode', 'anyascii'])
    return k


for _ in range(cases):
    t = text()
    check('random slugify', 'slugify', (t,), options())
    if R.random() < .3:
        check('bytes input', 'slugify', (R.choice([bytes, bytearray])(t.encode('utf-8', 'surrogatepass')[R.randrange(3):]),), options())
    s = t if R.random() < .5 else ''.join(R.choice('ab  -x\u2003') for _ in range(R.randrange(12)))
    check('smart_truncate', 'smart_truncate', (s,), dict(max_length=R.choice([0, 1, 2, 3, 5, 8, -1, -3, True, 2.0, 2.5, 5.5, None]),
          word_boundary=R.random() < .6, separator=R.choice([' ', '-', '', '  ', 'x', 'ab', None, '\u2003 ']), save_order=R.random() < .5))
    if not t.isascii():
        good, total = counts.get('private filter', (0, 0))
        counts['private filter'] = good + (o_filter(t) == b_filter(t)), total + 1

# Odd arguments and errors. Callables make a fresh object for each side.
odd = [dict(max_length=v) for v in (None, 'x', True, 1.5, 5.0, float('nan'), float('inf'), -float('inf'), 10**30, -10**30, 0.5, -0.5, [], 3 + 0j)]
odd += [dict(separator=v) for v in (None, 1, b'-', [])]
odd += [dict(stopwords=v) for v in (None, 'the', 5, [1, 'the'], [b'the'], [[]], {'the': 1}, {'the'}, (), lambda: iter(['the', 'THE']), lambda: (x for x in 'ab'))]
odd += [dict(replacements=v) for v in (None, 5, ['ab'], ['abc'], [('a',)], [(1, 'b')], [('a', None)], {'ab': 1}, {'a': 1},
        lambda: iter([('a', 'aa')]), lambda: [iter(('a', 'aa'))], lambda: iter([iter(('a', 'aa'))]), [('a', 'aa'), 5])]
odd += [dict(regex_pattern=v) for v in (None, 5, b'x', '(', '[', re.compile(b''), re.compile('(?:)'), r'(?i)[A-F]', [])]
odd += [dict(replacement_stage='x'), dict(replacement_stage=None), dict(replacement_stage=[]), dict(backend='x'), dict(backend=None),
        dict(algorithm='x'), dict(algorithm=None), dict(nope=1), dict(entities='yes', lowercase=0, word_boundary='')]
for t in ('', 'the Quick a-b-a', 'thé Ünï ab a', '&#65; a &nope;', 'aaaa', "'a'", 5, None, [], b'a\xffb', memoryview(b'a')):
    for k in odd:
        for lowercase in (True, False):
            for more in ({}, {'algorithm': 'modern'}, {'word_boundary': True, 'max_length': 4}, {'separator': ''}, {'allow_unicode': True}):
                check('odd arguments', 'slugify', (t,), {'backend': 'text-unidecode', 'lowercase': lowercase, **more, **k})
        if 'max_length' in k or 'separator' in k:
            for wb in (True, False):
                if not isinstance(t, (bytes, memoryview)):
                    check('odd truncation', 'smart_truncate', (t,), {'word_boundary': wb, 'max_length': 3, **k})
for n in (4299, 4300, 4301):
    for a in ('legacy', 'modern'):
        for t in ('&#' + '0' * (n - 2) + '65; &#66;', '&#x' + '0' * n + '41;', '٣' * n + ',1'):
            check('long numbers', 'slugify', (t,), {'algorithm': a, 'backend': 'text-unidecode'})
for t in ('a' * 10**6, "'" * 10**6, '-' * 10**6, '&' * 10**6, '&#1' * 300000, "1," * 500000, ",'" * 400000, 'Σ' * 300000, '影' * 300000,
          '가' * 300000, '&amp;' * 200000, ('word ' * 200000), '\u0301' * 20000, 'a\u0301\u0323' * 100000):
    for k in ({}, {'algorithm': 'modern', 'max_length': 50000, 'word_boundary': True}, {'allow_unicode': True}, {'max_length': 5000, 'separator': '::'}):
        check('very long', 'slugify', (t,), {'backend': 'text-unidecode', **k})
for kind, (good, total) in counts.items():
    print(f'{kind}: {good} of {total} equal')
print('all: %d of %d equal' % tuple(map(sum, zip(*counts.values()))))
sys.exit(bool(wrong))
