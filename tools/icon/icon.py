"""Symbole aus icon.svg: pip install resvg-py pillow"""
import resvg_py, io, os; from PIL import Image
h=os.path.dirname(os.path.abspath(__file__)); z=os.path.join(h,'..','..','app'); s=open(os.path.join(h,'icon.svg'),encoding='utf-8').read(); im=Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=s,width=1024,height=1024)))).convert('RGB')
for n in (180,192,512): im.resize((n,n),Image.LANCZOS).save(os.path.join(z,f'icon-{n}.png'),optimize=True)
m=Image.new('RGB',(1024,1024),(255,150,80)); m.paste(im.resize((1024,1024))); k=im.resize((840,840),Image.LANCZOS); b=im.resize((1024,1024)).copy()
from PIL import ImageFilter; b=b.filter(ImageFilter.GaussianBlur(30)); b.paste(k,(92,92)); im.resize((512,512),Image.LANCZOS).save(os.path.join(z,'icon-maskable.png'),optimize=True); im.resize((48,48),Image.LANCZOS).save(os.path.join(z,'favicon.png'))
