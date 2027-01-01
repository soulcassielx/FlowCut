"""Original static SVG graphics and animated, illustrative profile GIFs.
Generates repository documentation media only; no video/audio footage from references.
Requires Pillow; does not change the FlowCut runtime.
"""
from pathlib import Path
import math, html
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]/"media"
(ROOT/"profiles").mkdir(parents=True,exist_ok=True)
(ROOT/"icons").mkdir(parents=True,exist_ok=True)
BG="#0B1015"; CARD="#131C24"; BORDER="#283744"; FG="#F2F6F8"; MUTED="#9EADB8"; ACC="#21CDFD"
icons={
 "flow":"M4 18L9 5H19L16 11H12L9 18Z M13 14H20L16 20H10",
 "download":"M12 3V15M7 10L12 15L17 10M5 16V20H19V16",
 "runtime":"M5 6H19V18H5Z M8 10L11 12L8 14M13 14H16",
 "profiles":"M4 5H10V11H4Z M14 5H20V11H14Z M4 15H10V21H4Z M14 15H20V21H14Z",
 "research":"M5 4H14L19 9V20H5Z M14 4V9H19 M8 12H16 M8 16H14",
 "timeline":"M4 5H20V9H4Z M4 12H13V16H4Z M15 12H20V16H15Z M4 19H17",
 "check":"M12 3L21 7V13C21 17 17 20 12 22C7 20 3 17 3 13V7Z M7.5 12L10.5 15L16.5 9",
 "settings":"M4 6H20M4 12H20M4 18H20 M8 3V9 M16 9V15 M10 15V21",
 "arrow":"M4 12H20M14 6L20 12L14 18",
 "code":"M9 6L3 12L9 18M15 6L21 12L15 18M13 4L11 20",
 "book":"M4 5H11C13 5 14 6 14 9V20C13 18 11 18 4 18Z M14 9C14 6 16 5 18 5H21V18H18C16 18 14 19 14 20",
 "motion":"M4 20L9 10L13 15L20 4M15 4H20V9"
}
for name,path in icons.items():
 (ROOT/"icons"/(name+".svg")).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none"><rect width="24" height="24" rx="5" fill="{CARD}" stroke="{BORDER}"/><path d="{path}" stroke="{ACC}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
# Readme graphical title – decorative, not an actual proprietary interface.
(ROOT/"hero.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="440" viewBox="0 0 1280 440"><defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0b1015"/><stop offset="1" stop-color="#172832"/></linearGradient><pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="#263642" opacity=".45"/></pattern><linearGradient id="accent"><stop stop-color="#21CDFD"/><stop offset="1" stop-color="#9EF8E6"/></linearGradient></defs><rect width="1280" height="440" rx="26" fill="url(#bg)"/><rect x="1" y="1" width="1278" height="438" rx="26" fill="url(#grid)" stroke="#30454F"/><g transform="translate(65 62)"><rect width="70" height="70" rx="18" fill="#21CDFD"/><path d="M19 46L31 16H53L47 29H37L30 46ZM39 37H54L45 51H33" fill="#0b1015"/></g><text x="158" y="109" fill="#9EADB8" font-family="Arial,sans-serif" font-size="20" letter-spacing="4">THE NARRATION-FIRST ENGINE</text><text x="60" y="218" fill="#F2F6F8" font-family="Arial,sans-serif" font-size="104" font-weight="800" letter-spacing="-5">Flow<tspan fill="#21CDFD">Cut</tspan></text><text x="67" y="270" fill="#9EADB8" font-family="Arial,sans-serif" font-size="26">One runtime. Nine styles. Frame-accurate direction.</text><rect x="66" y="307" width="250" height="42" rx="21" fill="#14252D" stroke="#35616D"/><text x="86" y="334" fill="#9EF8E6" font-family="Arial,sans-serif" font-weight="700" font-size="15" letter-spacing="1">v0.5.7 / OFFLINE VERIFIED</text><g transform="translate(820 57)"><rect width="393" height="326" rx="20" fill="#0B1015" stroke="#334652"/><rect x="18" y="18" width="357" height="178" rx="12" fill="#172832"/><circle cx="197" cy="107" r="63" fill="none" stroke="#345363" stroke-width="1.5"/><circle cx="197" cy="107" r="44" fill="none" stroke="#21CDFD" stroke-width="3" stroke-dasharray="135 150" transform="rotate(-90 197 107)"/><path d="M184 84L224 107L184 130Z" fill="#21CDFD"/><text x="35" y="45" fill="#9EADB8" font-family="Arial,sans-serif" font-size="13">COMPOSITION</text><path d="M26 221H367 M26 246H367 M26 273H367 M26 299H367" stroke="#263642"/><rect x="31" y="231" width="111" height="12" rx="4" fill="#21CDFD"/><rect x="151" y="231" width="95" height="12" rx="4" fill="#31505A"/><rect x="255" y="231" width="106" height="12" rx="4" fill="#31505A"/><rect x="31" y="256" width="162" height="12" rx="4" fill="#4D7F85"/><rect x="202" y="256" width="159" height="12" rx="4" fill="#2C464F"/><path d="M33 288L41 282L47 296L53 284L59 288L65 278L71 298L77 282L83 288L91 283L97 295L103 280L109 288L117 281L123 297L129 283L135 288L143 278L149 297L155 282L161 288L170 281L176 295L182 280L188 287L196 282L202 296L208 280L214 288L222 282L228 297L234 281L240 287L248 281L254 296L260 281L266 288L275 282L281 296L287 281L293 288L301 280L307 297L313 283L319 288L327 282L333 295L339 282L345 288L359 288" fill="none" stroke="#21CDFD" stroke-width="1.8"/><path d="M197 211V309" stroke="#EAF6F8" stroke-width="1.5"/><path d="M190 211H204L197 219Z" fill="#EAF6F8"/></g></svg>''')
# Single pipeline visual with semantic tokens.
steps=[("01","Narration","Audio + research"),("02","Grill Me","Profile + decisions"),("03","Source","Rights + matching"),("04","Direct","Frame timeline"),("05","Render","Preview + review"),("06","Verify","Final gate")]
g=[]
for i,(num,title,sub) in enumerate(steps):
 x=24+i*205;g.append(f'<rect x="{x}" y="35" width="185" height="103" rx="13" fill="{CARD}" stroke="{BORDER}"/><text x="{x+13}" y="57" font-family="Arial,sans-serif" font-size="12" fill="{ACC}" font-weight="700">{num}</text><text x="{x+13}" y="86" font-family="Arial,sans-serif" font-size="22" fill="{FG}" font-weight="700">{title}</text><text x="{x+13}" y="110" font-family="Arial,sans-serif" font-size="13" fill="{MUTED}">{sub}</text>')
 if i<5:g.append(f'<path d="M{x+185} 86H{x+201}M{x+197} 82L{x+201} 86L{x+197} 90" stroke="{ACC}" fill="none" stroke-width="1.5"/>')
(ROOT/"workflow.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="170" viewBox="0 0 1260 170"><rect width="1260" height="170" rx="18" fill="{BG}"/>'+"".join(g)+'</svg>')
# Profile GIFs: all original graphical examples, with different motion motifs.
profiles=[
 ("github-clean-product","GitHub Clean Product","A useful tool. Prove the benefit.","#21CDFD","repo"),
 ("how-things-work","How Things Work","Show the hidden mechanism.","#73E5BD","network"),
 ("documentary","Investigative Documentary","Evidence first. Reveal the story.","#E5B578","doc"),
 ("business","Business Editorial","A comparison with a clear takeaway.","#7BA3FF","bars"),
 ("tech","Technology Editorial","Focus on the feature that matters.","#90C8FF","tech"),
 ("education","Educational & Science","Make the invisible understandable.","#A7DB8A","orbit"),
 ("cinematic","Cinematic & Speculative","A scene with depth and direction.","#B19BFF","cinema"),
 ("minimal","Minimal Editorial","One idea, clearly told.","#F1E7D4","minimal"),
 ("short-form","Fast Short-Form","A strong hook. A concise reveal.","#FC67B6","fast")]
W,H=432,244
fontbase="/usr/share/fonts/truetype/dejavu"
def font(size,bold=False,mono=False):
 return ImageFont.truetype(f"{fontbase}/DejaVuSans{'Mono' if mono else ''}{'-Bold' if bold else ''}.ttf",size)
def rgb(h):return tuple(bytes.fromhex(h[1:]))
def blend(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(rgb(a) if isinstance(a,str) else a,rgb(b) if isinstance(b,str) else b))
def line(d,pts,fill,width=2):d.line(pts,fill=fill,width=width,joint="curve")
def text(d,xy,t,sz=14,c=FG,b=False,m=False):d.text(xy,t,font=font(sz,b,m),fill=c)
def box(d,xy,r=8,fill=CARD,outline=BORDER,w=1):d.rounded_rectangle(xy,r,fill,outline=outline,width=w)
def ease(t):return t*t*(3-2*t)
def frame(item,j,n=42):
 ident,title,sub,a,k=item; im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
 for x in range(0,W,24):line(d,[(x,0),(x,H)],"#10171E",1)
 for y in range(0,H,24):line(d,[(0,y),(W,y)],"#10171E",1)
 t=j/(n-1);p=ease((1-math.cos(t*math.tau))/2);a2=blend(a,BG,.50)
 box(d,(12,12,W-12,H-12),12,CARD,BORDER);text(d,(24,23),"FLOWCUT / STYLE STUDY",10,MUTED,True,True);text(d,(24,39),title,19,FG,True)
 box(d,(24,68,W-24,188),10,"#0B1219",BORDER)
 if k=="repo":
  box(d,(49,87,131,168),10,"#1A2C36",a2)
  d.polygon([(74,114),(91,99),(108,114),(101,122),(91,114),(81,122)],fill=a);d.polygon([(74,138),(91,153),(108,138),(101,130),(91,138),(81,130)],fill=a)
  box(d,(151,90,376,162),8,"#192730",BORDER)
  text(d,(164,99),"LOCAL TOOLS",13,FG,True)
  for i,(label,m) in enumerate([("Fast setup",.7),("Useful output",.9)]):
   y=122+i*18;d.rectangle((165,y+3,165+int(24+85*p*m),y+7),fill=a);text(d,(286,y-1),label,9,MUTED)
 elif k=="network":
  coords=[(66,128),(169,102),(169,153),(279,102),(279,153),(366,128)]
  for u,v in [(0,1),(0,2),(1,3),(2,4),(3,5),(4,5),(1,4)]:
   x,y=coords[u];X,Y=coords[v];line(d,[(x,y),(X,Y)],BORDER,2);q=(p+.12*u)%1;d.ellipse((x+(X-x)*q-4,y+(Y-y)*q-4,x+(X-x)*q+4,y+(Y-y)*q+4),fill=a)
  for i,(x,y) in enumerate(coords):
   box(d,(x-18,y-15,x+18,y+15),7,"#182A34",a if i in (0,5) else BORDER)
   text(d,(x-5,y-7),str(i+1),11,FG,True)
 elif k=="doc":
  box(d,(89,82,343,174),6,"#E9DFCC","#A8987A");text(d,(103,92),"FIELD NOTES",13,"#302C29",True)
  for i in range(4):d.rectangle((103,116+i*11,302-(i%3)*24,119+i*11),fill="#AA9E89")
  d.rounded_rectangle((102,134,102+int(190*p),143),3,fill="#D0A36F")
  text(d,(278,94),"ARCHIVE 04",9,"#6D655B",False,True)
 elif k=="bars":
  for i,(v,label) in enumerate([(.4,"A"),(.65,"B"),(.92,"C")]):
   y=89+i*28;text(d,(49,y+3),label,12,MUTED,True)
   box(d,(70,y,325,y+17),4,"#1B2A35");box(d,(70,y,70+int(251*v*(.17+.83*p)),y+17),4,a)
   text(d,(341,y+1),str(int(100*v*p)),10,FG,True)
 elif k=="tech":
  box(d,(50,83,382,172),8,"#182631",BORDER);d.ellipse((61,91,68,98),fill=a);d.ellipse((73,91,80,98),fill="#647582")
  line(d,[(62,107),(370,107)],BORDER)
  for i in range(3):
   x=65+i*104;box(d,(x,116,x+91,159),6,"#0E1922",a if i==int(2.99*p) else BORDER)
   d.rectangle((x+9,127,x+54,130),fill=MUTED);d.rectangle((x+9,139,x+35+int(13*p),144),fill=a)
  x=70+int(281*p);d.polygon([(x,150),(x+8,167),(x+11,159),(x+18,158)],fill=FG)
 elif k=="orbit":
  cx,cy=213,127;d.ellipse((cx-62,cy-35,cx+62,cy+35),outline=BORDER,width=2);d.ellipse((cx-27,cy-27,cx+27,cy+27),fill="#21444B",outline=a,width=2)
  x=cx+62*math.cos(t*math.tau);y=cy+35*math.sin(t*math.tau);d.ellipse((x-9,y-9,x+9,y+9),fill=a)
  line(d,[(cx,cy),(x,y)],MUTED,1);text(d,(46,86),"CAUSE",10,MUTED,True);text(d,(301,157),"EFFECT",10,a,True)
 elif k=="cinema":
  d.ellipse((157,78,263,184),fill="#1D2C44");d.ellipse((170,91,250,171),fill="#374168");d.arc((170,91,250,171),180,340,fill=a,width=3)
  d.polygon([(25,187),(92,125+int(9*p)),(154,162),(207,141),(279,187)],fill="#14212F")
  d.polygon([(159,187),(282,111-int(8*p)),(405,187)],fill="#213046")
  d.polygon([(25,187),(132,159),(206,187)],fill="#0B1219")
  text(d,(38,87),"WHAT IF?",12,FG,True)
 elif k=="minimal":
  text(d,(58,89),"Less noise.",24,FG,True);text(d,(58,123),"More meaning.",24,blend(a,BG,.12),True)
  d.rounded_rectangle((58,159,58+int(281*p),163),2,fill=a)
 else:
  words=["HOOK","ONE IDEA","TAKEAWAY"];i=min(2,int(t*3));text(d,(43,95),words[i],32,a,True)
  for q in range(3):box(d,(45+q*112,147,146+q*112,156),4,a if q==i else BORDER)
  d.rectangle((45,170,45+int(342*t),174),fill=a)
 text(d,(24,198),sub,11,MUTED);line(d,[(24,222),(W-25,222)],BORDER,1);line(d,[(24,222),(24+(W-49)*t,222)],a,2)
 return im
for item in profiles:
 frames=[frame(item,j) for j in range(42)]
 frames[0].save(ROOT/"profiles"/(item[0]+".gif"),save_all=True,append_images=frames[1:],duration=80,loop=0,optimize=True,disposal=2)
 # Static fallback also useful for accessibility and asset previews.
 frames[21].save(ROOT/"profiles"/(item[0]+".png"),optimize=True)
print("Created",len(profiles),"original animated profile previews, icons and banners")
