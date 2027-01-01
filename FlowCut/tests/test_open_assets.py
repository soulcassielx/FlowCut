"""Offline checks: fixture provider and ASR; never claim a live download or GPU job."""
import copy, hashlib, io, json, tempfile, unittest, wave
from pathlib import Path
from unittest import mock
from flowcut import acquire, catalog, plan, research, sources, render
from flowcut.common import ROOT, digest, read, write

PAYLOAD=b"synthetic test fixture only"
def page(kind="image",description="An image of the moon",license="https://creativecommons.org/licenses/by/4.0/"):
    mime,ext={"image":("image/png","png"),"video":("video/webm","webm"),"sound":("audio/ogg","oga")}[kind]
    return {"ns":6,"pageid":1,"title":"File:Fixture."+ext,"imageinfo":[{"mime":mime,"width":128,"height":128,"size":len(PAYLOAD),"sha1":hashlib.sha1(PAYLOAD).hexdigest(),"url":"https://upload.wikimedia.org/wikipedia/commons/a/ab/Fixture."+ext,"extmetadata":{k:{"value":v} for k,v in {"LicenseUrl":license,"Artist":"<b>Test creator</b>","ImageDescription":description,"Credit":"Test source","Restrictions":[]}.items()}}]}
class Response(io.BytesIO):
    def __init__(self,data=PAYLOAD,mime="image/png"):
        super().__init__(data);self.headers={"Content-Type":mime}
class TestProvider(unittest.TestCase):
    def setUp(self):
        self.cfg=acquire.cfg_for()
    def test_allowed_image(self):
        c=acquire.candidate(page(),"image","moon")
        self.assertEqual(c["license"],"CC BY 4.0");self.assertEqual(c["creator"],"Test creator")
    def test_cc0(self):
        self.assertEqual(acquire.candidate(page(license="https://creativecommons.org/publicdomain/zero/1.0/"),"image","moon")["license"],"CC0 1.0")
    def test_license_rejections(self):
        for license in ("https://creativecommons.org/licenses/by-sa/4.0/","https://creativecommons.org/licenses/by-nc/4.0/","https://creativecommons.org/licenses/by-nd/4.0/","https://creativecommons.org/publicdomain/mark/1.0/","https://creative-commons.example/licenses/by/4.0/"):
            with self.subTest(license=license),self.assertRaises(ValueError):acquire.candidate(page(license=license),"image","moon")
    def test_restrictions_arrays_and_nonfree(self):
        for key,value in (("Restrictions",["personality rights"]),("NonFree",True),("DeletionReason","Pending deletion")):
            p=page();p["imageinfo"][0]["extmetadata"][key]={"value":value}
            with self.subTest(key=key),self.assertRaises(ValueError):acquire.candidate(p,"image","moon")
    def test_sound(self):
        self.assertEqual(acquire.candidate(page("sound","Sound effect: rain on road"),"sound","rain","sfx")["sound_role"],"sfx")
        for desc,role in [("Piano music and rain sound","sfx"),("Unclear recording","sfx"),("Sound of rain","music"),("Melody","ambience")]:
            with self.assertRaises(ValueError):acquire.candidate(page("sound",desc),"sound","rain",role)
    def test_video_needs_silence(self):
        with self.assertRaises(ValueError):acquire.candidate(page("video","Moon video"),"video","moon")
        self.assertEqual(acquire.candidate(page("video","Silent moon video"),"video","moon")["kind"],"video")
    def test_unsafe_paths(self):
        for url in ("http://upload.wikimedia.org/wikipedia/commons/a", "https://upload.wikimedia.org.evil.example/wikipedia/commons/a","https://upload.wikimedia.org/other/path","https://evil.example/a"):
            p=page();p["imageinfo"][0]["url"]=url
            with self.assertRaises(ValueError):acquire.candidate(p,"image","moon")
        self.assertEqual(acquire.commons_title("https://commons.wikimedia.org/wiki/File:Moon_photo.png"),"File:Moon photo.png")
        self.assertIsNone(acquire.commons_title("https://example.org/wiki/File:Moon.png"))
    def test_huge_dimensions(self):
        p=page();p["imageinfo"][0]["width"]=999999
        with self.assertRaises(ValueError):acquire.candidate(p,"image","moon")
    def test_contact_required(self):
        self.cfg["operator_contact"]=""
        c=acquire.Commons(self.cfg)
        with self.assertRaisesRegex(ValueError,"operator_contact"):c.api({"titles":"File:Fixture.png"})
        self.assertTrue(c.budget.stop)
    def test_download_integrity_reuse_and_tamper(self):
        c=acquire.candidate(page(),"image","moon")
        client=acquire.Commons(self.cfg)
        media={"video_codec":"png","has_audio":False,"width":128,"height":128,"duration":0}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(client,"read_response",side_effect=lambda *args:Response()), mock.patch("flowcut.acquire.inspect_media",return_value=media):
            out=Path(tmp); f,new=client.download(c,out)
            self.assertTrue(new);self.assertEqual(f.read_bytes(),PAYLOAD)
            meta=read(f.with_suffix(f.suffix+".json"));self.assertFalse(meta["source_reviewed"]);self.assertEqual(meta["sha256"],digest(f))
            self.assertEqual(client.download(c,out),(f,False))
            f.write_bytes(b"tampered data");meta["sha256"]=digest(f);write(f.with_suffix(f.suffix+".json"),meta)
            with self.assertRaisesRegex(ValueError,"integrity"):client.download(c,out)
    def test_corrupt_transfer_is_removed(self):
        c=acquire.candidate(page(),"image","moon")
        with tempfile.TemporaryDirectory() as tmp:
            client=acquire.Commons(self.cfg);out=Path(tmp)
            with mock.patch.object(client,"read_response",return_value=Response(b"invalid")):
                with self.assertRaisesRegex(ValueError,"SHA1"):client.download(c,out)
            self.assertEqual(list(out.iterdir()),[])
    def test_video_with_audio_is_rejected(self):
        c=acquire.candidate(page("video","Silent moon video"),"video","moon")
        media={"video_codec":"vp9","has_audio":True,"width":128,"height":128,"duration":8}
        with tempfile.TemporaryDirectory() as tmp:
            client=acquire.Commons(self.cfg);out=Path(tmp)
            with mock.patch.object(client,"read_response",return_value=Response(mime="video/webm")),mock.patch("flowcut.acquire.inspect_media",return_value=media):
                with self.assertRaisesRegex(ValueError,"silent"):client.download(c,out)
            self.assertEqual(list(out.iterdir()),[])
    def test_request_limit(self):
        c=acquire.Commons(self.cfg,acquire.Budget(requests=self.cfg["max_api_requests"]))
        with self.assertRaisesRegex(RuntimeError,"budget"):c.api({"titles":"File:Fixture.png"})
    def test_disabled_drive(self):
        cfg=read(ROOT/"config/google-drive.json");cfg["mode"]="disabled"
        with mock.patch("flowcut.sources.read",return_value=cfg),mock.patch("flowcut.sources.run") as run:
            self.assertFalse(sources.sync_drive()["available"]);run.assert_not_called()
class TestAudioOnly(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/"job";p=self.p
        with mock.patch("flowcut.plan.project",return_value=p):plan.new_project("job")
        self.wav=p/"input/voiceover/narration.wav"
        with wave.open(str(self.wav),"wb") as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b"\x00\x00"*40000)
        # Deliberate synthetic ASR metadata, not a real GPU Whisper run.
        self.narration="நிலவு பூமியை சுற்றி வருகிறது"
        self.beat={"id":"a","narration":self.narration,"visual":"Moon orbiting Earth diagram","search":"Moon Earth orbit","visual_kind":"image","sound":"rain","sound_role":"sfx","source_links":[]}
        self.r=p/"input/RESEARCH.md"
        self.r.write_text("# Research\n```json\n"+json.dumps({"beats":[self.beat]},ensure_ascii=False)+"\n```\n",encoding="utf-8")
        write(p/"analysis/transcript.json",{"source":str(self.wav),"sha256":digest(self.wav),"duration":5,"language":"ta","segments":[{"id":0,"start":0.2,"end":4.8,"text":self.narration}]})
        plan.mark(p,"transcript","passed")
    def tearDown(self):self.tmp.cleanup()
    def match_empty(self):
        p=self.p
        with mock.patch("flowcut.catalog.require_gpu"),mock.patch("flowcut.catalog.roots_for",return_value=[("supplied",p/"input/footage")]):
            result=catalog.index_assets(p);self.assertEqual(result["assets"],0)
            plan.mark(p,"catalog","passed",result)
            result=catalog.match(p)
            plan.mark(p,"matches","passed",result)
        return result
    def test_audio_only_and_retrieval_fixture(self):
        p=self.p
        self.assertEqual(research.prepare(p)["mapped"],1)
        m=self.match_empty();self.assertEqual(m["visual_gaps"],1);self.assertEqual(m["audio_gaps"],1)
        client=acquire.Commons(acquire.cfg_for())
        media={"video_codec":"png","has_audio":False,"width":128,"height":128,"duration":0}
        with mock.patch.object(client,"search",side_effect=lambda q,k,r:[page()] if k=="image" else []),mock.patch.object(client,"read_response",side_effect=lambda *args:Response()),mock.patch("flowcut.acquire.inspect_media",return_value=media):
            report=acquire.retrieve(p,client)
        self.assertEqual(len(report["downloaded"]),1)
        self.assertEqual(read(p/"state.json")["stages"]["catalog"]["status"],"pending")
        self.assertTrue((p/report["downloaded"][0]["path"]).is_file())
    def test_ambiguous_plain_markdown(self):
        self.r.write_text("Research notes without structured beats.",encoding="utf-8")
        self.assertEqual(research.prepare(self.p)["needs_editor_mapping"],[0])
        write(self.p/"analysis/catalog.json",{"assets":[]})
        with mock.patch("flowcut.catalog.require_gpu"),self.assertRaisesRegex(ValueError,"Resolve every narration"):catalog.match(self.p)
    def test_research_change_invalidates(self):
        research.prepare(self.p);self.match_empty()
        self.r.write_text("Changed",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"Inputs changed"):acquire.retrieve(self.p)
    def test_voiceover_change_invalidates(self):
        research.prepare(self.p);self.match_empty()
        self.wav.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"Voiceover changed"):research.match_fingerprint(self.p)
    def test_graphics_only_timeline(self):
        research.prepare(self.p);self.match_empty()
        for f in ("DIRECTION.md","ASSET_PLAN.md"):(self.p/"plan"/f).write_text("Directed original animation")
        write(self.p/"plan/timeline.json",read(ROOT/"templates/timeline.example.json"))
        plan.mark(self.p,"direction","passed")
        self.assertTrue(plan.validate_project(self.p)["passed"])
    def test_unreviewed_candidate_cannot_render(self):
        t=read(ROOT/"templates/timeline.example.json");t["shots"][0].update(kind="asset",asset_id="xyz",source_start_sec=0)
        a={"type":"visual","rights":"licensed","provider":"wikimedia-commons","media":{"duration":0}}
        errors,_=plan.validate_timeline(t,{"xyz":a},{"duration":5})
        self.assertTrue(any("rights" in e for e in errors))
    def test_old_review_not_accepted_after_rematch(self):
        p=self.p;research.prepare(p);self.match_empty()
        write(p/"plan/timeline.json",read(ROOT/"templates/timeline.example.json"))
        review={"match_context_sha256":digest(p/"analysis/match-context.json"),"timeline_sha256":digest(p/"plan/timeline.json"),"direction_sha256":digest(p/"plan/DIRECTION.md"),"asset_plan_sha256":digest(p/"plan/ASSET_PLAN.md"),"verdict":"pass","reviewers":[{"agent_run_id":"fixture1","fresh_context":True,"focus":"direction","verdict":"pass"},{"agent_run_id":"fixture2","fresh_context":True,"focus":"timeline","verdict":"pass"}]}
        write(p/"reports/plan-review.json",review);self.assertTrue(plan.require_plan_review(p))
        queries=read(p/"analysis/visual-queries.json");queries[0]["visual"]="New visual";write(p/"analysis/visual-queries.json",queries);self.match_empty()
        with self.assertRaisesRegex(ValueError,"stale"):plan.require_plan_review(p)

if __name__=="__main__":unittest.main()
