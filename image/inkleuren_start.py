"""Draait scripts/inkleuren.py van het model in de FreeCAD-GUI en sluit FreeCAD daarna af, ook bij een fout."""
import os, sys, traceback
c = 1
try:
    g = {'__name__': 'inkleuren'}
    if os.environ.get('NAAM'): g['NAAM'] = os.environ['NAAM']
    def print(*a, **k): sys.__stdout__.write(' '.join(map(str, a)) + '\n'); sys.__stdout__.flush()
    g['print'] = print
    exec(compile(open('scripts/inkleuren.py').read(), 'scripts/inkleuren.py', 'exec'), g)
    c = 0
except BaseException:
    traceback.print_exc(file=sys.__stderr__); sys.__stderr__.flush()
os._exit(c)
