"""controle.py model A.FCStd B.FCStd   zelfde onderdelen in beide modellen, en is B ingekleurd?
controle.py beeld x.png              is de render niet leeg?"""
import re, sys, zipfile
def namen(f):
    t = zipfile.ZipFile(f).read('Document.xml').decode('utf8', 'replace'); return set(re.findall(r'<Object type="[^"]*" name="([^"]*)"', t))
if sys.argv[1] == 'model':
    a, b = map(namen, sys.argv[2:4]); print(len(a), 'en', len(b), 'onderdelen')
    if a != b: sys.exit('Verschil: weg %s, nieuw %s' % (sorted(a - b)[:10], sorted(b - a)[:10]))
    if not a: sys.exit('Geen onderdelen gelezen')
    if 'GuiDocument.xml' not in zipfile.ZipFile(sys.argv[3]).namelist(): sys.exit('Niet ingekleurd')
else:
    import numpy as np; from PIL import Image
    s = np.asarray(Image.open(sys.argv[2]).convert('L')).std(); print('spreiding %.1f' % s)
    if s < 8: sys.exit('Beeld is (bijna) leeg')
