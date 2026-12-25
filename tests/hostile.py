"""Raw garbage, threads and worst cases: nothing here may crash Python or grow memory."""
import ctypes
import os
import random
import resource
import sys
import threading
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from slugify_blood import _native as n, slugify, smart_truncate

R = random.Random(7)
traps = 0
out = ctypes.create_string_buffer(4096)
for i in range(200000):
    pick = (lambda: R.choice([0x26, 0x23, 0x80, 0xBF, 0xC3, 0xE2, 0xED, 0xF0, 0xF4, 0xFF, 0x27, 0x2D, R.randrange(256)]))
    data = bytes(pick() for _ in range(R.randrange(24)))
    options = b'' if R.random() < .5 else n.pack('-', [('a', 'b')], ['x'])[:R.randrange(40)] + bytes(R.randrange(3) for _ in range(R.randrange(9)))
    got = n._run(data, len(data), R.getrandbits(48), R.randrange(-2**63, 2**63) if R.random() < .3 else R.randrange(-5, 20), options, len(options), ctypes.addressof(out), R.choice([0, 1, 4096]))
    traps += got == 0
print('garbage calls: 200000, refused by a trap:', traps)
assert slugify('Still fine é') == 'still-fine-e'

bad = []
def work(k):
    for i in range(3000):
        t = f'Thread {k} é {i} ' * (1 + i % 90)
        if slugify(t, max_length=40).split('-')[:4] != ['thread', str(k), 'e', str(i)]: bad.append(t)
ts = [threading.Thread(target=work, args=(k,)) for k in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]
print('threads: 8 x 3000 calls, wrong:', len(bad))

peak = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024 // (1 if sys.platform != 'darwin' else 1024)
for _ in range(2000): slugify('Ünï &amp; ' * 200, algorithm='modern')
before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
for _ in range(30000): slugify('Ünï &amp; ' * 200, algorithm='modern', stopwords=['a'])
def one(): slugify('é ' * 500)
for _ in range(3000):
    t = threading.Thread(target=one); t.start(); t.join()
print('peak growth over 30000 calls and 3000 threads: %d KB' % ((resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - before) // 1024))

for name, f in {
    'marks': lambda: slugify('a' + '\u0301\u0323' * 200000, allow_unicode=True),
    'replace': lambda: slugify('a' * 1000000, replacements=[('a' * 500 + 'b', 'x')]),
    'separator': lambda: smart_truncate('a' * 1000000 + 'b', 5, True, 'a' * 500 + 'b'),
    'entities': lambda: slugify('&#' + '1' * 1000000),
    'stop words': lambda: slugify('ab ' * 200000, stopwords=['w%d' % i for i in range(20000)]),
    'sigmas': lambda: slugify('AΣ' + '\u0301' * 300000 + 'Σ', allow_unicode=True),
}.items():
    t = time.perf_counter(); f(); print(f'{name}: {(time.perf_counter() - t) * 1000:.0f} ms')
assert not bad
