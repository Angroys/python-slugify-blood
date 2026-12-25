"""Times both packages in one process, taking turns; medians of 9 runs, in ms."""
import json
import os
import statistics
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from slugify import slugify as original
from slugify_blood import slugify as blood

titles = [f"{i}: How We Built a 1,{i % 900 + 100}-Node Cluster (and Why It Didn't Fail)" for i in range(10000)]
accented = [f"Déjà vu n° {i} : l'été à São Paulo & Łódź" for i in range(10000)]
cyrillic = [f'Компьютерные новости {i} из Москвы' for i in range(10000)]
ascii_mb = ' '.join(titles)[:1000000]
mixed_mb = (' '.join(accented[:3000]) + ' '.join(cyrillic[:3000]) + '影師嗎 한국어 ' * 5000)[:300000]
T = {'backend': 'text-unidecode'}
cases = [
    ('one 11-letter title x1000', ['Hello World'] * 1000, {}),
    ('10,000 English titles', titles, {}),
    ('10,000 accented titles, default backend', accented, {}),
    ('10,000 accented titles, backend=text-unidecode', accented, T),
    ('10,000 Cyrillic titles, backend=text-unidecode', cyrillic, T),
    ('10,000 Cyrillic titles, allow_unicode', cyrillic, {'allow_unicode': True}),
    ('10,000 titles, max_length, stopwords, replacements', titles, dict(max_length=40, word_boundary=True, stopwords=['a', 'and', 'the'], replacements=[['&', 'and']])),
    ('10,000 accented titles, algorithm=modern', accented, dict(T, algorithm='modern')),
    ('10,000 titles, own regex_pattern', titles, {'regex_pattern': r'[^-a-z0-9_]+'}),
    ('one 1 MB English text', [ascii_mb], {}),
    ('one 300,000-letter mixed text', [mixed_mb], {}),
    ('one 300,000-letter mixed text, allow_unicode modern', [mixed_mb], {'allow_unicode': True, 'algorithm': 'modern'}),
]
rows = []
for name, texts, options in cases:
    assert [original(t, **options) for t in texts[:500]] == [blood(t, **options) for t in texts[:500]]
    times = ([], [])
    for i in range(9):
        for which in ((0, 1) if i % 2 else (1, 0)):
            f = (original, blood)[which]
            start = time.perf_counter()
            for t in texts:
                f(t, **options)
            times[which].append((time.perf_counter() - start) * 1000)
    a, b = map(statistics.median, times)
    rows.append({'case': name, 'original_ms': round(a, 3), 'blood_ms': round(b, 3)})
    print(f'{name:55} {a:9.3f} {b:9.3f}  {a / b:5.1f}x', flush=True)
if len(sys.argv) > 1:
    json.dump(rows, open(sys.argv[1], 'w'), indent=1)
