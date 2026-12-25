"""Compares the command lines and signatures of the two packages."""
import inspect
import os
import subprocess
import sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
import slugify as O, slugify_blood as B
runs = [['--help'], [], ['Hello', 'World'], ['Ünï &amp; x', '--allow-unicode'], ['a', '--stdin'], ['--stdin'], ['x', '--max-length', 'q'],
        ['a b c', '--max-length', '3', '--word-boundary', '--save-order', '--separator', '_'], ['--replacements', 'a->b', '--', 'aXa'],
        ['--replacements', 'ab', '--', 'aXa'], ['The A', '--stopwords', 'the', 'b'], ['a&#39;b', '--algorithm', 'modern'], ['x', '--algorithm', 'z'],
        ['é', '--backend', 'text-unidecode', '--no-lowercase'], ['A&#65;&#x41;&amp;', '--no-entities', '--no-decimal', '--no-hexadecimal'],
        ['a_b', '--regex-pattern', '[^a-z_]+'], ['x', '--replacement-stage', 'pre', '--replacements', 'x->|->y'], ['--bogus']]
same = 0
for argv in runs:
    a, b = (subprocess.run([sys.executable, '-m', m, *argv], input='Stdin téxt', capture_output=True, text=True, cwd=root) for m in ('slugify', 'slugify_blood'))
    clean = lambda r: (r.returncode, ' '.join(r.stdout.replace('slugify_blood', 'slugify').split()), ' '.join(r.stderr.replace('slugify_blood', 'slugify').split()))
    same += clean(a) == clean(b)
    if clean(a) != clean(b): print('DIFF', argv, clean(a), clean(b))
print(f'command line: {same} of {len(runs)} equal')
for n in ('slugify', 'smart_truncate', 'add_uppercase_char'):
    assert str(inspect.signature(getattr(O, n))) == str(inspect.signature(getattr(B, n))), n
print('signatures: 3 of 3 equal')
