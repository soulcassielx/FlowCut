"""Generate silent, attributed, looped GIF excerpts from specifically reviewed Commons sources."""
import concurrent.futures, hashlib, json, os, pathlib, subprocess, tempfile, urllib.parse, urllib.request

root=pathlib.Path(__file__).resolve().parents[1]
sources=json.loads((root/'media/gallery-sources.json').read_text())
output=root/'media/gallery'
output.mkdir(parents=True,exist_ok=True)
user_agent='FlowCutDocumentationGallery/1.0 (https://github.com/soulcassielx/FlowCut; public licensed media excerpts)'
def call(*args):
    subprocess.run(args,check=True)
def fetch(url, dest):
    req=urllib.request.Request(url,headers={'User-Agent': user_agent})
    with urllib.request.urlopen(req,timeout=120) as response, open(dest,'wb') as f:
        final=urllib.parse.urlparse(response.geturl())
        if final.scheme!='https' or final.hostname!='upload.wikimedia.org':
            raise ValueError('Unexpected media origin: '+response.geturl())
        import shutil
        shutil.copyfileobj(response,f)
    return response.geturl()
def render(s):
    # The source file page, original author and license were independently checked.
    name=s['filename'].replace(' ','_')
    page='https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(name)
    # Wikimedia Commons original file storage: deterministic MD5 path for the canonical filename.
    digest=hashlib.md5(name.encode()).hexdigest()
    url=f'https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/'+urllib.parse.quote(name)
    with tempfile.TemporaryDirectory(prefix='flowcut-gallery-') as tmp:
        tmp=pathlib.Path(tmp); source=tmp/'source.webm'; palette=tmp/'palette.png'
        media_url=fetch(url,source)
        # Preserve the full image, its aspect ratio, and any in-picture credit. Do not remove watermarks.
        filters='fps=12,scale=720:416:force_original_aspect_ratio=decrease:flags=lanczos,pad=720:416:(ow-iw)/2:(oh-ih)/2:color=0x101014,setsar=1'
        prefix=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-ss',str(s['start']),'-i',str(source),'-t',str(s['duration']),'-an','-sn','-dn']
        gif=output/(s['id']+'.gif')
        call(*prefix,'-vf',filters+',palettegen=max_colors=160:stats_mode=diff','-frames:v','1',str(palette))
        call(*prefix[:-5],'-i',str(palette),*prefix[-5:],'-filter_complex',f'[0:v]{filters}[v];[v][1:v]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle','-loop','0',str(gif))
        if not gif.is_file() or gif.stat().st_size<10000: raise ValueError('Invalid gif '+s['id'])
        for n,offset in enumerate([0.8,3.8,6.8]):
            call('ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-ss',str(offset),'-i',str(gif),'-vf','scale=360:208:flags=lanczos','-frames:v','1',str(output/f'{s["id"]}-{n}.jpg'))
        call('ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-ss','3.8','-i',str(gif),'-frames:v','1',str(output/(s['id']+'.png')))
        result=dict(s,source_page=page,media_url=media_url,gif_bytes=gif.stat().st_size,gif_sha256=hashlib.sha256(gif.read_bytes()).hexdigest())
        print(f'{s["id"]}: {result["gif_bytes"]:,} bytes',flush=True)
        return result

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(render,sources))
# Contact sheet for review: 3 frames from every GIF, rows follow sources.json.
from PIL import Image,ImageDraw
sheet=Image.new('RGB',(1080,len(results)*240),(19,20,24))
draw=ImageDraw.Draw(sheet)
for y,s in enumerate(results):
    draw.text((8,y*240+9),s['id'],fill='white')
    for n in range(3):
        p=output/f'{s["id"]}-{n}.jpg'
        with Image.open(p) as im: sheet.paste(im,(n*360,y*240+28))
        p.unlink()
sheet.save(output/'review-contact-sheet.jpg',quality=86)
(output/'manifest.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
credits=['# Profile gallery media credits','','These are silent excerpts from external, openly licensed videos, not FlowCut-generated outputs. Each loop is trimmed, resized with aspect ratio preserved and color-quantized; audio is omitted. Third-party GIF and poster adaptations remain under their source licenses; share-alike files are distributed under the indicated same license. Credits do not imply endorsement.','','| Profile | Source and creator | License | Original interval |','|---|---|---|---|']
for s in results:
    credits.append(f'| {s["id"]} | [{s["title"]}]({s["source_page"]}) — {s["author"].replace("|","—")} | [{s["license"]}]({s["license_url"]}) | {s["start"]:g}–{s["start"]+s["duration"]:g}s |')
(output/'CREDITS.md').write_text('\n'.join(credits)+'\n',encoding='utf-8')
