"""Resource regression/safety + offline job fixture. No GPU, ASR, EGM or render claimed."""
import copy, csv, hashlib, base64, io, json, tarfile, tempfile, unittest, wave
from pathlib import Path
from unittest import mock
from flowcut import resources as r, plan, catalog, research
from flowcut.common import ROOT, read, write, digest
SVG=b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" data-slot="icon"><path d="M0 0L1 1"/></svg>'
def tar_bytes(files):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode="w:gz") as t:
        for name,data in files:
            x=tarfile.TarInfo(name);x.size=len(data);t.addfile(x,io.BytesIO(data))
    return b.getvalue()
class Registry(unittest.TestCase):
    def test_starter_hashes(self):
        v=r.verify_registry();self.assertTrue(v["passed"],v);self.assertEqual(v["starter_assets_verified"],2732)
    def test_catalogue_rows(self):
        a=r.entries();self.assertEqual(len(a),1109);self.assertEqual(sum(x["mode"]=="poly-api" for x in a.values()),879);self.assertEqual(len(r.packs()),45)
        with (ROOT/"docs/RESOURCE_CATALOGUE.csv").open(encoding="utf-8-sig") as f:self.assertEqual(len(list(csv.DictReader(f))),len(a))
    def test_pack_verifications(self):
        v=read(ROOT/"reports/PINNED_PACK_VERIFICATION.json");self.assertEqual({x["source_id"] for x in v},set(r.packs()));self.assertTrue(all(x["status"]!="blocked" and x["items"]>0 for x in v))
    def test_actual_sfx(self):
        a=r.search("whoosh","sfx");self.assertTrue(a["installed_candidates"]);self.assertEqual(a["installed_candidates"][0]["source_id"],"sfx-cc0-whoosh")
    def test_tamil_fonts(self):
        a=r.search("noto sans tamil","font");self.assertTrue(a["installed_candidates"]);self.assertTrue(any("tamil" in x["name"] for x in a["installed_candidates"]))
    def test_original_layers(self):
        a=r.search("halftone","overlay");self.assertTrue(any(x["source_id"]=="flowcut-design-starter" for x in a["installed_candidates"]))
    def test_pack_license(self):
        row=r.packs()["icon-lucide-static"];b=tar_bytes([("package/LICENSE",b"ISC License"),("package/icons/fixture.svg",SVG),("package/malicious.js",b"throw Error()")]);row={**row,"integrity":"sha512-"+base64.b64encode(hashlib.sha512(b).digest()).decode()}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            m=r.extract_pack(row,b,p);self.assertEqual(len(m["items"]),1);self.assertFalse(list(p.rglob("*.js")))
    def test_malicious_archive(self):
        row=r.packs()["icon-lucide-static"];b=tar_bytes([("../evil",b"bad"),("package/LICENSE",b"ISC"),("package/icons/x.svg",SVG)]);row={**row,"integrity":"sha512-"+base64.b64encode(hashlib.sha512(b).digest()).decode()}
        with tempfile.TemporaryDirectory() as td,self.assertRaisesRegex(ValueError,"Unsafe"):
            r.extract_pack(row,b,Path(td))
    def test_mismatched_integrity(self):
        with self.assertRaisesRegex(ValueError,"integrity"):r.verify_pack(b"wrong",r.packs()["icon-lucide-static"])
    def test_unsafe_svg(self):
        for s in (b'<svg onload="alert(1)"/>',b'<svg><script/></svg>',b'<svg><image href="https://example.org/a"/></svg>',b'<!DOCTYPE svg><svg/>',b'<svg><path fill="url(http://x)"/></svg>'):
            with self.subTest(s=s),self.assertRaises(ValueError):r.safe_svg(s)
        self.assertTrue(r.safe_svg(SVG))
    def test_url_allowlist(self):
        for u in ("https://registry.npmjs.org.evil/a","http://registry.npmjs.org/a","https://registry.npmjs.org/x/../y","https://registry.npmjs.org@evil/a"):
            with self.assertRaises(ValueError):r.checked_url(u,"registry.npmjs.org","/")
    def test_manual_source_not_auto_downloaded(self):
        with mock.patch("flowcut.resources.fetch_bytes") as get:
            result=r.sync(["drive-zfootage-magenta","soundcn","local-music"])
            self.assertFalse(result["passed"]);get.assert_not_called()
    def test_corrupt_cache_identity(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"poly-marble_01"
            import shutil
            shutil.copytree(r.target_for("poly-marble_01"),p)
            m=read(p/"manifest.json");asset=m["items"][0];(p/asset["path"]).write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError,"bytes"):r.verified_manifest(p)
    def test_manifest_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"poly-marble_01"
            import shutil
            shutil.copytree(r.target_for("poly-marble_01"),p)
            m=read(p/"manifest.json");m["items"][0]["tags"].append("fake");write(p/"manifest.json",m)
            with self.assertRaisesRegex(ValueError,"integrity lock"):r.verified_manifest(p)
class Job(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.p=Path(self.temp.name)/"job"
        with mock.patch("flowcut.plan.project",return_value=self.p):plan.new_project("job")
        self.audio=self.p/"input/voiceover/narration.wav"
        with wave.open(str(self.audio),"wb") as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b"\0\0"*40000)
        write(self.p/"analysis/transcript.json",{"source":str(self.audio),"sha256":digest(self.audio),"duration":5,"language":"ta","segments":[{"id":0,"start":0,"end":5,"text":"தமிழ் narration"}]})
        plan.mark(self.p,"transcript","passed")
        write(self.p/"analysis/visual-queries.json",[{"segment":0,"visual":"security lock","resources":[{"role":"texture","query":"grain","purpose":"subtle archival surface"},{"role":"icon","query":"lock","purpose":"security symbol"}],"sound":"whoosh","sound_role":"sfx"}])
    def tearDown(self):self.temp.cleanup()
    def test_prepare_resolve(self):
        p=self.p;self.assertGreaterEqual(r.prepare(p)["requests"],4)
        with mock.patch("flowcut.resources.fetch_bytes") as f:
            o=r.resolve(p);self.assertEqual(o["download_attempts"],0);f.assert_not_called()
        rows=read(p/"analysis/resource-matches.json")["requests"]
        self.assertTrue(any(x["shortlist"]["installed_candidates"] for x in rows))
    def test_auto_source_resource_ensure_current(self):
        p=self.p
        with mock.patch("flowcut.resources.fetch_bytes") as f:
            a=r.ensure_ready(p,False);self.assertEqual(a["status"],"resolved")
            b=r.ensure_ready(p,False);self.assertEqual(b["status"],"current")
            req=read(p/"analysis/resource-requests.json");req[0]["query"]="different font";write(p/"analysis/resource-requests.json",req)
            self.assertEqual(r.ensure_ready(p,False)["status"],"resolved")
            f.assert_not_called()
    def test_no_review_no_approval(self):
        x=r.search("grain","texture")["installed_candidates"][0]
        with self.assertRaisesRegex(ValueError,"review"):r.approve(self.p,x["id"],"texture","Not reviewed",False)
    def test_approve_role_mismatch(self):
        x=r.search("lock","icon")["installed_candidates"][0]
        with self.assertRaisesRegex(ValueError,"type mismatch"):r.approve(self.p,x["id"],"sfx","Fixture only actual review",True)
    def test_approve_and_stage_icons(self):
        p=self.p;x=r.search("lock","icon")["installed_candidates"][0]
        sel=r.approve(p,x["id"],"icon","Synthetic test attestation only",True)
        self.assertEqual(read(p/"state.json")["stages"]["catalog"]["status"],"pending")
        t=read(ROOT/"templates/timeline.example.json");t["shots"][0]["elements"][0]["resource_ids"]=[sel["resource_id"]]
        write(p/"plan/timeline.json",t);write(p/"analysis/catalog.json",{"assets":[],"errors":[]})
        write(p/"analysis/matches.json",[]);write(p/"analysis/match-context.json",research.match_fingerprint(p))
        plan.mark(p,"matches","passed")
        for f in ("DIRECTION.md","ASSET_PLAN.md"):(p/"plan"/f).write_text("Synthetic test direction",encoding="utf-8")
        plan.mark(p,"direction","passed")
        write(p/"reports/plan-review.json",{"match_context_sha256":digest(p/"analysis/match-context.json"),"timeline_sha256":digest(p/"plan/timeline.json"),"direction_sha256":digest(p/"plan/DIRECTION.md"),"asset_plan_sha256":digest(p/"plan/ASSET_PLAN.md"),"verdict":"pass","reviewers":[{"agent_run_id":"test-fixture-only-1","fresh_context":True,"focus":"direction","verdict":"pass"},{"agent_run_id":"test-fixture-only-2","fresh_context":True,"focus":"timeline","verdict":"pass"}]})
        out=plan.stage_assets(p);self.assertIn(sel["resource_id"],out);self.assertTrue(plan.verify_staged_assets(p))
        self.assertTrue((p/"composition"/out[sel["resource_id"]]["license_path"]).is_file())
        self.assertTrue((p/"output/CREDITS.md").is_file())
        # Changed actual staged resource notice must invalidate render.
        (p/"composition"/out[sel["resource_id"]]["license_path"]).write_text("tamper")
        with self.assertRaisesRegex(ValueError,"license mismatch"):plan.verify_staged_assets(p)
    def test_unapproved_element(self):
        t=read(ROOT/"templates/timeline.example.json");t["shots"][0]["resource_ids"]=["r-"+"0"*32]
        with self.assertRaisesRegex(ValueError,"unapproved"):r.chosen(self.p,t)
    def test_sfx_import_to_catalog(self):
        p=self.p;x=r.search("whoosh","sfx")["installed_candidates"][0]
        s=r.approve(p,x["id"],"sfx","Synthetic test attestation only",True)
        self.assertTrue(s["catalog_id"]);f=next((p/"input/researched/resource-audio").glob("*.ogg"))
        a=read(f.with_suffix(f.suffix+".json"));a.update(id=s["catalog_id"],path=str(f),sha256=digest(f))
        r.verify_audio(p,a)
        f.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError,"changed"):r.verify_audio(p,a)
    def test_local_priority_hint(self):
        p=self.p;f=p/"input/footage/lock.svg";f.write_bytes(SVG)
        candidates=r.local_candidates(p,"icon","lock");self.assertEqual(candidates[0]["path"],str(f.resolve()))
    def test_manual_license_rejected(self):
        with self.assertRaisesRegex(ValueError,"Restricted"):
            r.manual_import(self.p,"mixkit-impact",self.audio,"sfx","Synthetic sample license basis","https://mixkit.co/free-sound-effects/impact/","CC BY-NC","https://creativecommons.org/licenses/by-nc/4.0/",True)
    def test_selected_hash_fingerprint(self):
        p=self.p;before=research.match_fingerprint(p);x=r.search("lock","icon")["installed_candidates"][0]
        r.approve(p,x["id"],"icon","Synthetic fixture attestation",True)
        self.assertNotEqual(before,research.match_fingerprint(p))
if __name__=="__main__":unittest.main()
