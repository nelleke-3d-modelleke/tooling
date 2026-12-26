"""Overzichtsblad: contact.py uit.jpg breedte kolommen bestand..."""
import sys; from PIL import Image,ImageDraw; Image.MAX_IMAGE_PIXELS=None
u,w,k=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); q=[]
for f in sys.argv[4:]:
    try: i=Image.open(f).convert('RGB'); i.thumbnail((w,w)); ImageDraw.Draw(i).text((3,3),f.split('/')[-1][:40],fill='red'); q.append(i)
    except Exception as e: print(f,e)
rij=[q[i:i+k] for i in range(0,len(q),k)]; im=Image.new('RGB',(w*k,sum(max(i.height for i in r) for r in rij))); y=0
for r in rij:
    for j,i in enumerate(r): im.paste(i,(j*w,y))
    y+=max(i.height for i in r)
im.save(u)
