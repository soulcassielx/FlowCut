"""Bounded, source-verified Wikimedia Commons media retrieval.

No arbitrary URL downloading, music downloads, scripts, or credentialed APIs.
A file is a licensed candidate, not automatic permission to publish. Agent verifies
source page and watches/listens before approval; CLIP/CLAP rerank on CUDA.
"""
from dataclasses import dataclass
from html.parser import HTMLParser
import hashlib, json, re, tempfile, time, urllib.parse, urllib.request, urllib.error
from pathlib import Path
from .common import ROOT, read, write, utc, digest, inspect_media
from .plan import require_stage, mark

API="https://commons.wikimedia.org/w/api.php"
API_HOST="commons.wikimedia.org"
MEDIA_HOST="upload.wikimedia.org"
MIMES={"image/jpeg":("image",".jpg"),"image/png":("image",".png"),"image/gif":("image",".gif"),"image/webp":("image",".webp"),"video/webm":("video",".webm"),"video/ogg":("video",".ogv"),"video/mp4":("video",".mp4"),"audio/ogg":("sound",".oga"),"application/ogg":("sound",".oga"),"audio/mpeg":("sound",".mp3"),"audio/wav":("sound",".wav"),"audio/x-wav":("sound",".wav"),"audio/flac":("sound",".flac"),"audio/x-flac":("sound",".flac"),"audio/opus":("sound",".opus")}
BAD_AUDIO=re.compile(r"\b(?:music|musical|song|songs|melody|melodies|instrumental|orchestra|orchestral|soundtrack|songwriter|remix|anthem|album|concert|singing|vocals|piano|guitar|beat|beats|composition|ringtones?|jingle|lyrics)\b",re.I)
GOOD_AUDIO=re.compile(r"\b(?:sound effects?|sfx|foley|field recording|ambient sounds?|ambient noise|sound of|soundscape|non[- ]musical|footsteps?|keyboard|typing|clicks?|rain|thunder|waterfall|wind|door|traffic|bird calls?|animal sounds?|waves|ocean|engine noise|clock ticking)\b",re.I)
class TextExtractor(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
    def handle_data(self,data):self.parts.append(data)
def plain(value):
    if not isinstance(value,str):return ""
    x=TextExtractor();x.feed(value);return " ".join(" ".join(x.parts).split())[:1200]
def raw_metadata(info,key):
    value=info.get("extmetadata",{}).get(key,{})
    return value.get("value") if isinstance(value,dict) else None
def metadata(info,key):
    return plain(raw_metadata(info,key))
def neutral(value):
    return value is None or value is False or value==[] or value=={} or (isinstance(value,str) and value.strip().lower() in ("","none","no","false","0"))
def checked_url(url,host):
    if not isinstance(url,str):raise ValueError("Missing URL")
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or u.hostname!=host or u.port not in (None,443) or u.username or u.password or "\\" in url or any(ord(x)<32 for x in url):
        raise ValueError("URL is not an allowed HTTPS provider host")
    if host==MEDIA_HOST and not u.path.startswith("/wikipedia/commons/"):raise ValueError("Not a Commons media path")
    return url
class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self,host): self.host=host
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        checked_url(newurl,self.host)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def commons_title(url):
    try:checked_url(url,API_HOST)
    except (ValueError,TypeError):return None
    u=urllib.parse.urlsplit(url);path=urllib.parse.unquote(u.path)
    if not path.startswith("/wiki/File:"):return None
    title=path[len("/wiki/"):].replace("_"," ")
    return title if 5<len(title)<=260 and not any(ord(x)<32 for x in title) and "|" not in title else None
def source_url(title):
    return "https://commons.wikimedia.org/wiki/"+urllib.parse.quote(title.replace(" ","_"),safe=":")
def license_info(info):
    short=metadata(info,"LicenseShortName");raw=metadata(info,"LicenseUrl")
    creator=metadata(info,"Artist")
    if not neutral(raw_metadata(info,"Restrictions")) or not neutral(raw_metadata(info,"NonFree")) or not neutral(raw_metadata(info,"DeletionReason")):
        raise ValueError("Additional use restrictions, non-free or deletion metadata require manual review")
    try:u=urllib.parse.urlsplit(raw)
    except ValueError:raise ValueError("Malformed license URL")
    if (u.hostname=="creativecommons.org" and u.scheme in ("http","https") and not u.username and not u.password and u.port in (None,80,443)):
        path=u.path.rstrip("/")
        if path=="/publicdomain/zero/1.0":
            return {"license":"CC0 1.0","license_url":"https://creativecommons.org/publicdomain/zero/1.0/","creator":creator or "See source page","rights":"candidate-open-license"}
        if re.fullmatch(r"/licenses/by/(?:2\.0|2\.5|3\.0|4\.0)",path) and creator:
            return {"license":"CC BY "+path.rsplit("/",1)[-1],"license_url":"https://creativecommons.org"+path+"/","creator":creator,"rights":"candidate-open-license"}
    # No automatic reliance on ambiguous public-domain assertions. Explicit US-only PD is not enough.
    raise ValueError("License not an explicitly supported CC0 or unported CC BY license")
def sound_safe(page,info):
    description=" ".join([page.get("title",""),metadata(info,"ImageDescription"),metadata(info,"ObjectName")]+[x.get("title","") for x in page.get("categories",[])])
    description=re.sub(r"non[- ]musical","sound effect",description,flags=re.I)
    return bool(GOOD_AUDIO.search(description)) and not BAD_AUDIO.search(description)
def candidate(page,wanted,query,role=None):
    if page.get("ns")!=6 or not isinstance(page.get("title"),str) or not page["title"].startswith("File:"):raise ValueError("Not a Commons file page")
    info=page.get("imageinfo",[{}])[0]
    mime=info.get("mime")
    if mime not in MIMES:raise ValueError("Unsupported file type")
    kind,ext=MIMES[mime]
    if wanted=="visual" and kind not in ("image","video") or wanted in ("image","video","sound") and kind!=wanted:raise ValueError("Wrong media type")
    if kind=="sound" and (role not in ("sfx","ambience") or not sound_safe(page,info)):raise ValueError("Not a clearly described non-musical SFX/ambience candidate")
    if kind=="video" and BAD_AUDIO.search(" ".join([page["title"],metadata(info,"ImageDescription")])):raise ValueError("Music-related video rejected")
    if kind=="video" and not re.search(r"\b(?:silent|no audio|no sound|without (?:audio|sound))\b",metadata(info,"ImageDescription")+" "+page["title"],re.I):
        raise ValueError("Remote video must be explicitly described as silent; otherwise use an image or original graphic")
    license=license_info(info)
    media_url=checked_url(info.get("url"),MEDIA_HOST)
    if not urllib.parse.urlsplit(media_url).path.startswith("/wikipedia/commons/"):raise ValueError("Not a Commons media path")
    if kind in ("image","video"):
        w,h=info.get("width"),info.get("height")
        if not dimensions_ok(w,h):raise ValueError("Unsupported media dimensions")
    size=info.get("size");sha=info.get("sha1")
    if not isinstance(size,int) or size<=0 or not isinstance(sha,str) or not re.fullmatch(r"[a-z0-9]{1,40}",sha):raise ValueError("Missing provider file size/hash")
    return {"provider":"wikimedia-commons","title":page["title"],"page_id":page.get("pageid"),"kind":kind,"ext":ext,"mime":mime,"bytes":size,"provider_sha1":sha,"media_url":media_url,"source_url":source_url(page["title"]),"description":metadata(info,"ImageDescription"),"attribution":metadata(info,"Attribution") or metadata(info,"Credit"),"credit":metadata(info,"Credit"),"attribution_required":raw_metadata(info,"AttributionRequired"),"search_query":query,"sound_role":role if kind=="sound" else None,**license}

def dimensions_ok(w,h):
    return type(w) is int and type(h) is int and 0<w<=8192 and 0<h<=8192 and w*h<=40_000_000

def sha1_matches(hex_digest,provider):
    # MediaWiki Imageinfo sha1 convention is hexadecimal; accept documented base36 representations too.
    if re.fullmatch(r"[0-9a-f]{40}",provider):return hex_digest==provider
    try:return int(hex_digest,16)==int(provider,36)
    except ValueError:return False

@dataclass
class Budget:
    requests:int=0
    downloads:int=0
    bytes:int=0
    stop:bool=False

class Commons:
    def __init__(self,cfg,budget=None):
        self.cfg=cfg;self.budget=budget or Budget()
    def read_response(self,url,host):
        checked_url(url,host)
        if self.budget.stop:raise RuntimeError("Provider retry deferred")
        contact=self.cfg.get("operator_contact","").strip()
        if not contact or any(ord(x)<32 for x in contact) or not (re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",contact) or contact.startswith("https://")):
            self.budget.stop=True
            raise ValueError("Set your operator_contact in config/open-assets.json (email or HTTPS contact page) for Wikimedia API access")
        opener=urllib.request.build_opener(SafeRedirect(host))
        req=urllib.request.Request(url,headers={"User-Agent":self.cfg["user_agent"]+" Contact: "+contact,"Accept":"application/json" if host==API_HOST else "*/*"})
        try:
            response=opener.open(req,timeout=self.cfg["timeout_seconds"])
            try:checked_url(response.geturl(),host)
            except Exception:response.close();raise
            return response
        except urllib.error.HTTPError as e:
            if e.code in (403,429,503):self.budget.stop=True
            raise
    def api(self,params):
        if self.budget.requests>=self.cfg["max_api_requests"]:raise RuntimeError("Per-run API request budget reached")
        if self.budget.requests:time.sleep(0.25)
        self.budget.requests+=1
        q={"action":"query","format":"json","formatversion":2,"prop":"imageinfo|categories","iiprop":"url|mime|size|sha1|extmetadata","iiextmetadatafilter":"LicenseShortName|LicenseUrl|Artist|Credit|Attribution|AttributionRequired|Restrictions|NonFree|DeletionReason|ImageDescription|ObjectName","cllimit":"50",**params}
        with self.read_response(API+"?"+urllib.parse.urlencode(q),API_HOST) as res:
            raw=res.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:raise ValueError("Metadata response exceeded budget")
        data=json.loads(raw)
        if "error" in data:
            if data["error"].get("code") in ("maxlag","ratelimited","readonly"):self.budget.stop=True
            raise RuntimeError("Commons API rejected query: "+str(data["error"].get("code")))
        pages=data.get("query",{}).get("pages",[])
        return sorted(pages,key=lambda x:x.get("index",99999))
    def search(self,query,kind,sound_role=None):
        if kind not in ("image","video","sound"):raise ValueError(kind)
        # User research strings are data. Strip search operators/URLs and use bounded plain terms.
        terms=" ".join(re.findall(r"[\w'-]+",query,re.UNICODE))[:150]
        if not terms:return []
        filetype={"image":"bitmap","video":"video","sound":"audio"}[kind]
        suffix=" silent" if kind=="video" else ""
        text=terms+suffix+" filetype:"+filetype
        if kind=="sound":text+=" -music -song -melody"
        return self.api({"generator":"search","gsrsearch":text,"gsrnamespace":6,"gsrlimit":12})
    def exact(self,url):
        title=commons_title(url)
        return self.api({"titles":title}) if title else []
    def download(self,c,out):
        cfg=self.cfg;b=self.budget
        if b.stop or b.downloads>=cfg["max_downloads"]:raise RuntimeError("Download budget exhausted")
        max_size=cfg[{"image":"max_image_bytes","video":"max_video_bytes","sound":"max_sound_bytes"}[c["kind"]]]
        if c["bytes"]>max_size or b.bytes+c["bytes"]>cfg["max_total_bytes"]:raise ValueError("Asset exceeds size budget")
        if c["kind"]=="sound" and c["sound_role"] not in ("sfx","ambience"):raise ValueError("Music downloads forbidden")
        target=out/(hashlib.sha256((c["source_url"]+c["provider_sha1"]).encode()).hexdigest()[:24]+c["ext"])
        side=target.with_suffix(target.suffix+".json")
        if target.is_file() and side.is_file():
            old=read(side)
            h=hashlib.sha1()
            with target.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
            provenance=("provider","provider_sha1","source_url","license_url","creator","kind","mime","sound_role","bytes")
            if target.stat().st_size==c["bytes"] and sha1_matches(h.hexdigest(),c["provider_sha1"]) and old.get("sha256")==digest(target) and all(old.get(k)==c[k] for k in provenance):
                return target,False
            raise ValueError("Existing cached asset failed integrity; inspect manually")
        if target.exists() or side.exists():raise ValueError("Incomplete cached asset; inspect manually")
        out.mkdir(parents=True,exist_ok=True)
        # Count attempts and transferred bytes, including failures; no unlimited retries.
        b.downloads+=1
        h=hashlib.sha1();n=0;temp=None
        try:
            with tempfile.NamedTemporaryFile(dir=out,prefix=".fetch-",suffix=c["ext"],delete=False) as f:
                temp=Path(f.name)
                with self.read_response(c["media_url"],MEDIA_HOST) as res:
                    content=res.headers.get("Content-Type","").split(";",1)[0].strip().lower()
                    if content not in (c["mime"],"application/octet-stream") and not (c["mime"]=="application/ogg" and content=="audio/ogg"):raise ValueError("Unexpected response content type")
                    while True:
                        data=res.read(256*1024)
                        if not data:break
                        n+=len(data);b.bytes+=len(data)
                        if n>c["bytes"] or n>max_size or b.bytes>cfg["max_total_bytes"]:raise ValueError("Download exceeds metadata/budget")
                        h.update(data);f.write(data)
            if n!=c["bytes"] or not sha1_matches(h.hexdigest(),c["provider_sha1"]):raise ValueError("Downloaded content did not match provider size/SHA1")
            media=inspect_media(temp)
            if c["kind"] in ("image","video") and not dimensions_ok(media.get("width"),media.get("height")):raise ValueError("Decoded media exceeds dimensions")
            if c["kind"]=="image" and (not media.get("video_codec") or media["has_audio"]):raise ValueError("Invalid image media")
            if c["kind"]=="video" and (not media.get("video_codec") or media["has_audio"] or media["duration"]<=0):raise ValueError("Only verified silent video is eligible")
            if c["kind"]=="sound" and (not media["has_audio"] or media.get("video_codec") or not 0<media["duration"]<=120):raise ValueError("Unexpected audio or duration")
            data={**c,"sha256":digest(temp),"downloaded_at":utc(),"rights_basis":"Provider API metadata; source page and actual media must be reviewed before editing","tags":[c["search_query"],c["kind"]],"source_reviewed":False}
            temp.replace(target);temp=None
            try:write(side,data)
            except Exception:target.unlink(missing_ok=True);raise
            return target,True
        finally:
            if temp is not None:temp.unlink(missing_ok=True)

def cfg_for():
    cfg=read(ROOT/"config/open-assets.json")
    if cfg["download_music"] is not False or cfg["provider"]!="wikimedia-commons":raise ValueError("Music or unknown provider forbidden")
    for field,limit in {"max_api_requests":100,"max_downloads":50,"candidates_per_gap":5,"max_image_bytes":30*1024**2,"max_video_bytes":100*1024**2,"max_sound_bytes":20*1024**2,"max_total_bytes":500*1024**2,"timeout_seconds":60}.items():
        if not isinstance(cfg[field],int) or isinstance(cfg[field],bool) or not 0<cfg[field]<=limit:raise ValueError("Invalid acquisition bound: "+field)
    return cfg

def retrieve(p,client=None):
    require_stage(p,"matches")
    from .research import match_fingerprint
    if read(p/"analysis/match-context.json")!=match_fingerprint(p):raise ValueError("Inputs changed; rematch before retrieval")
    matches=read(p/"analysis/matches.json")
    queries={str(q["segment"]):q for q in read(p/"analysis/visual-queries.json")} if (p/"analysis/visual-queries.json").exists() else {}
    cfg=cfg_for();client=client or Commons(cfg)
    report={"time":utc(),"provider":cfg["provider"],"enabled":cfg["enabled"],"downloaded":[],"reused":[],"errors":[],"gaps":[]}
    # Existing acceptable local footage wins. Only retrieve for gaps, never for music.
    if cfg["enabled"]:
        for row in matches:
            q=queries.get(str(row["segment"]),{})
            v=q.get("search") or row["visual_query"];s=row.get("audio_query","");role=row.get("sound_role")
            needs=[]
            if row.get("visual_gap") and cfg["download_visuals"]:
                preferred=q.get("visual_kind","either")
                # Search stills first unless moving footage requested; both are bounded candidates.
                kinds=["video","image"] if preferred=="video" else ["image","video"] if preferred=="either" else ["image"]
                needs.append((v,[k for k in kinds if k!="video" or cfg["download_video"]],None))
            if row.get("audio_gap") and s and role in ("sfx","ambience") and cfg["download_nonmusical_sfx"]:needs.append((s,["sound"],role))
            for terms,kinds,soundrole in needs:
                accepted=0;seen=set()
                for kind in kinds:
                    if accepted>=cfg["candidates_per_gap"] or client.budget.stop or client.budget.downloads>=cfg["max_downloads"] or client.budget.requests>=cfg["max_api_requests"]:break
                    pages=[]
                    # Exact per-beat Commons citation first; never raw non-provider URLs.
                    if kind!="sound":
                        for url in (q.get("source_links",[]) if isinstance(q.get("source_links"),list) else [])[:3]:
                            if commons_title(url):
                                try:pages.extend(client.exact(url))
                                except Exception as exc:report["errors"].append({"segment":row["segment"],"provider_error":type(exc).__name__+": "+str(exc)[:300]})
                    if not client.budget.stop:
                        try:pages.extend(client.search(terms,kind,soundrole))
                        except Exception as exc:report["errors"].append({"segment":row["segment"],"provider_error":type(exc).__name__+": "+str(exc)[:300]})
                    for page in pages:
                        if accepted>=cfg["candidates_per_gap"] or client.budget.stop or client.budget.downloads>=cfg["max_downloads"]:break
                        try:c=candidate(page,kind,terms,soundrole)
                        except (ValueError,KeyError,IndexError,TypeError):continue
                        if c["source_url"] in seen:continue
                        seen.add(c["source_url"])
                        try:
                            f,new=client.download(c,p/"input/researched"/"open-assets")
                            report["downloaded" if new else "reused"].append({"segment":row["segment"],"path":str(f.relative_to(p)),"source_url":c["source_url"],"kind":c["kind"],"license":c["license"]})
                            accepted+=1
                        except Exception as exc:report["errors"].append({"segment":row["segment"],"source_url":c["source_url"],"error":str(exc)[:300]})
                report["gaps"].append({"segment":row["segment"],"type":"sound" if soundrole else "visual","query":terms,"candidates":accepted,"fallback":"original graphics or no SFX" if accepted==0 else "CUDA match, then source and creative review"})
    report["budget"]={"requests":client.budget.requests,"download_attempts":client.budget.downloads,"bytes":client.budget.bytes,"provider_deferred":client.budget.stop}
    report["note"]="No download is guaranteed. Low-confidence or unavailable assets should be replaced with original animation; music is never fetched. Approved source checks and GPU relevance ranking are mandatory."
    write(p/"reports/open-assets.json",report)
    if report["downloaded"] or report["reused"]:mark(p,"catalog","pending",{"reason":"New open candidates; CUDA index and match again"})
    return report
