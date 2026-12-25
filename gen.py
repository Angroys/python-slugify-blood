"""Writes src/tables.blood from the running Python's unicodedata, html.entities and text-unidecode 1.3.

Run it with the Python version you target (Unicode data differs between versions), then rebuild.
"""
import os
import sys
import unicodedata as U
from html.entities import name2codepoint
from text_unidecode import unidecode

N = 0x110000
out = [f'/// Tables written by gen.py; do not edit. Unicode {U.unidata_version} character data (Unicode licence),\n'
       '/// HTML 4 entity names, and the transliterations of text-unidecode 1.3 (Artistic License), reorganised.\n'
       'namespace slugblood\n\n']


def arr(name, typ, xs):
    xs = list(xs)
    out.append(f'priv const {name}: [{typ}; {len(xs)}] = [\n')
    for i in range(0, len(xs), 24):
        out.append('    ' + ', '.join(map(str, xs[i:i + 24])) + ',\n')
    out.append(']\n\n')
    return len(xs)


def trie(name, typ, values):
    pages, index, blocks = {}, [], []
    for p in range(0, N, 256):
        b = tuple(values[p:p + 256])
        if b not in pages:
            pages[b] = len(pages)
            blocks += b
        index.append(pages[b])
    arr(name + '_P', 'u8' if len(pages) < 256 else 'u16', index)
    arr(name + '_B', typ, blocks)
    print(name, len(pages), 'pages')


def hangul(c):
    return 0xAC00 <= c < 0xAC00 + 11172


chars = [chr(c) for c in range(N)]
ccc = [U.combining(c) for c in chars]
nfkd = [U.normalize('NFKD', c) for c in chars]
pairs = {}
for c, ch in enumerate(chars):
    d = U.decomposition(ch)
    if d and d[0] != '<' and U.normalize('NFC', ch) == ch:
        parts = tuple(int(x, 16) for x in d.split())
        if len(parts) == 2:
            pairs[parts] = c
seconds = {b for _, b in pairs} | set(range(0x1161, 0x1176)) | set(range(0x11A8, 0x11C3))

prop, lower, trans, tpool, tindex, toff = [], [], [], [], {'': 0}, [0, 0]
dindex, dpool, doff = [], [], [0, 0]
for c, ch in enumerate(chars):
    f = 0
    if ch.isalnum(): f |= 1
    if U.category(ch) in ('Mn', 'Mc') and not (0xfe00 <= c <= 0xfe0f or 0xe0100 <= c <= 0xe01ef): f |= 2
    after_a, alone = ('A' + ch + '\u03a3').lower()[-1] == '\u03c2', (ch + '\u03a3').lower()[-1] == '\u03c2'
    if alone: f |= 4
    elif after_a: f |= 8
    if U.category(ch) == 'Nd': f |= 16 | U.decimal(ch) << 5
    if ccc[c] == 0 and U.normalize('NFKC', ch) == ch and c not in seconds: f |= 512
    if ccc[c] == 0 and nfkd[c] == ch: f |= 1024
    if any(ccc[ord(x)] and unidecode(x) for x in nfkd[c]): f |= 2048
    if nfkd[c].isascii(): f |= 4096
    prop.append(f)
    lo = ch.lower()
    assert len(lo) == 1 or c == 0x130
    lower.append(0 if lo == ch or c == 0x130 else ord(lo))
    t = '' if hangul(c) else unidecode(nfkd[c])
    assert t.isascii()
    if t not in tindex:
        tindex[t] = len(tindex)
        tpool += t.encode()
        toff.append(len(tpool))
    trans.append(tindex[t])
    if nfkd[c] == ch or hangul(c):
        dindex.append(0)
    else:
        dpool += map(ord, nfkd[c])
        doff.append(len(dpool))
        dindex.append(len(doff) - 2)
assert len(tindex) < 65536 and len(doff) < 65536
trie('PROP', 'u16', prop)
trie('CCC', 'u8', ccc)
trie('LOW', 'u32', lower)
trie('TR', 'u16', trans)
arr('TR_OFF', 'u32', toff)
arr('TR_POOL', 'u8', tpool)
trie('DE', 'u16', dindex)
arr('DE_OFF', 'u32', doff)
arr('DE_POOL', 'u32', dpool)
ps = sorted(pairs)
arr('PAIR_K', 'u64', [a << 32 | b for a, b in ps])
arr('PAIR_V', 'u32', [pairs[p] for p in ps])
ents = sorted((int.from_bytes(k.encode(), 'big'), v) for k, v in name2codepoint.items())
assert max(map(len, name2codepoint)) <= 8
arr('ENT_K', 'u64', [k for k, _ in ents])
arr('ENT_V', 'u32', [v for _, v in ents])
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, 'src', 'tables.blood'), 'w', encoding='ascii') as f:
    f.write(''.join(out))
with open(os.path.join(here, 'slugify_blood', '_unicode.py'), 'w', encoding='ascii') as f:
    f.write(f'# Written by gen.py: the Unicode version of the tables in the library.\nUNICODE = {U.unidata_version!r}\n')
