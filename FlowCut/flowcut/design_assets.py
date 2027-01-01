"""Original static design textures and overlays; no renderer or timeline.
Generated at packaging/setup, not during GPU video render. Deterministic, no external data.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def generate():
    rng=np.random.default_rng(472915)
    n=512; y,x=np.mgrid[0:n,0:n].astype('float32')
    def img(rgb):
        return Image.fromarray(np.clip(rgb,0,255).astype('uint8'))
    def rgba(color,alpha):
        a=np.zeros((n,n,4),dtype='uint8');a[:,:,:3]=color;a[:,:,3]=np.clip(alpha,0,255).astype('uint8');return Image.fromarray(a)
    def noise():return rng.normal(0,1,(n,n))
    def grain(center,strength):return center+strength*noise()
    g=grain(128,25)
    yield "film-grain-monochrome", "texture", img(g), ["film","grain","noise","soft light","monochrome"]
    p=grain(0,4)
    yield "paper-warm-fibres","texture",img(np.stack([235+p,225+p,204+p],axis=-1)),["paper","archive","pale","warm","document"]
    yield "photocopy-grunge","texture",img(254-32*np.abs(noise())-18*np.sin(x/9)**2),["grunge","photocopy","print","paper"]
    yield "noise-fine-dark","texture",img(grain(28,8)),["dark","grain","noise","cinematic"]
    def tile(name,kind,step,drawfn,tags):
        im=Image.new("RGBA",(n,n));d=ImageDraw.Draw(im)
        drawfn(d,step)
        return name,kind,im,tags
    def dots(d,s):
        for yy in range(0,n,s):
            for xx in range(0,n,s):d.ellipse((xx-1,yy-1,xx+1,yy+1),fill=(235,242,250,105))
    yield tile("dot-grid-subtle","overlay",24,dots,["dotted","grid","technical","points"])
    def grid(d,s):
        for i in range(0,n,s):d.line((i,0,i,n),fill=(170,200,235,62),width=1);d.line((0,i,n,i),fill=(170,200,235,62),width=1)
    yield tile("technical-grid","overlay",32,grid,["grid","blueprint","diagram","technical"])
    def half(d,s):
        for yy in range(0,n,s):
            for xx in range(0,n,s):
                r=2+int(6*(xx/n));d.ellipse((xx-r,yy-r,xx+r,yy+r),fill=(15,15,25,160))
    yield tile("halftone-gradient","overlay",20,half,["halftone","dotted","comic","print"])
    def diagonal(d,s):
        for i in range(-n,n*2,s):d.line((i,0,i+n,n),fill=(255,255,255,42),width=1)
    yield tile("diagonal-hatch","overlay",16,diagonal,["hatch","pattern","technical","diagonal"])
    yield "scanlines-light","overlay",rgba((225,245,255),np.where((y%5)<1,33,0)),["scanline","CRT","VHS","monitor"]
    def scratches(d,s):
        for _ in range(150):
            xx,yy=map(int,rng.integers(0,n,2));r=int(rng.integers(1,3));d.ellipse((xx,yy,xx+r,yy+r),fill=(255,255,245,int(rng.integers(15,150))))
        for _ in range(10):
            xx,yy=map(int,rng.integers(0,n,2));d.line((xx,yy,xx+int(rng.integers(-4,5)),min(n,yy+int(rng.integers(14,180)))),fill=(245,245,230,55),width=1)
    yield tile("dust-and-fine-scratches","overlay",1,scratches,["film dust","scratch","vintage","particles"])
    r=np.sqrt(((x-n/2)/(n*.72))**2+((y-n/2)/(n*.72))**2)
    yield "vignette-soft-black","overlay",rgba((0,0,0),np.clip((r-.37)*225,0,155)),["vignette","cinematic","shadow"]
    light=np.exp(-((x-n*.15)**2+(y-n*.25)**2)/(2*(n*.25)**2))
    yield "amber-light-leak","overlay",rgba((255,112,29),light*125),["light leak","glow","film burn","amber"]
    cold=np.exp(-((x-n*.75)**2+(y-n*.24)**2)/(2*(n*.31)**2))
    yield "blue-edge-glow","overlay",rgba((65,163,255),cold*100),["glow","light","blue","soft"]
    yield "charcoal-spotlight","background",img(np.stack([13+40*np.exp(-r*r*4),16+43*np.exp(-r*r*4),22+49*np.exp(-r*r*4)],axis=-1)),["dark","charcoal","premium","spotlight","background"]
    yield "teal-blue-cinematic","background",img(np.stack([12+9*cold+14*light,22+48*cold+24*light,34+67*cold+20*light],axis=-1)),["blue","teal","cinematic","gradient","background"]
    yield "sepia-archive-backdrop","background",img(np.stack([162+52*(1-r)+3*noise(),143+49*(1-r),111+46*(1-r)],axis=-1)),["sepia","archive","warm","paper","background"]
    def stars(d,s):
        for _ in range(240):
            xx,yy=map(int,rng.integers(0,n,2));v=int(rng.integers(35,170));d.point((xx,yy),fill=(172,205,255,v))
    yield tile("starfield-dust-layer","overlay",1,stars,["stars","space","dust","particles"])
    im=Image.new("RGBA",(n,n));d=ImageDraw.Draw(im)
    for iy in range(-45,n+45,18):
        pts=[(xx,int(iy+13*np.sin(xx/42+iy/50)+6*np.sin(xx/21-iy/40))) for xx in range(0,n+1,4)]
        d.line(pts,fill=(215,230,240,40),width=1)
    yield "topographic-flow-lines","overlay",im,["topographic","flow","line","waves","abstract"]
