"""Peak memory of one process: memory.py slugify|slugify_blood english|mixed|none"""
import importlib, os, resource, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
f = importlib.import_module(sys.argv[1]).slugify
kind = sys.argv[2]
f('é a')
if kind != 'none':
    text = ("How We Built a 1,234-Node Cluster " if kind == 'english' else 'Компьютер déjà 影師嗎 1,234 ') * (10000000 // (34 if kind == 'english' else 27))
    n = len(f(text)); del text
print(sys.argv[1], kind, round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576, 1), 'MB')
