import unittest, tempfile, copy, json
from pathlib import Path
from unittest import mock
from flowcut import plan, catalog, gpu, sources, review, render
from flowcut.common import ROOT, read, write, digest
class TestTimeline(unittest.TestCase):
    def setUp(self):
        self.t=read(ROOT/"templates/timeline.example.json");self.transcript={"duration":5}
    def validate(self): return plan.validate_timeline(self.t,{},self.transcript)
    def test_good(self): self.assertEqual(self.validate()[0],[])
    def test_gap(self):
        self.t["shots"][1]["start_frame"]=91
        self.assertTrue(any("gap" in x for x in self.validate()[0]))
    def test_overlap(self):
        self.t["shots"][1]["start_frame"]=89
        self.assertTrue(any("overlap" in x for x in self.validate()[0]))
    def test_offscreen(self):
        self.t["shots"][0]["elements"][0]["bounds"]=[1919,5,20,20]
        self.assertTrue(any("bounds" in x for x in self.validate()[0]))
    def test_duration(self):
        self.transcript["duration"]=6
        self.assertTrue(any("duration" in x for x in self.validate()[0]))
    def test_missing_audio(self):
        self.t["audio"]=[]
        self.assertTrue(any("voiceover" in x for x in self.validate()[0]))
    def test_rights(self):
        self.t["shots"][0].update(kind="asset",asset_id="abc",source_start_sec=0)
        errors,_=plan.validate_timeline(self.t,{"abc":{"type":"visual","rights":"pending","media":{"duration":1}}},self.transcript)
        self.assertTrue(any("rights" in x for x in errors))
        self.assertTrue(any("source duration" in x for x in errors))
    def test_negative_bounds(self):
        self.t["shots"][0]["elements"][0]["bounds"]=[0,0,-1,10]
        self.assertTrue(any("bounds" in x for x in self.validate()[0]))
class TestConfig(unittest.TestCase):
    def test_drive_ids(self):
        self.assertEqual(sources.drive_id("https://drive.google.com/drive/folders/ABC_23?usp=sharing"),"ABC_23")
        for bad in ("http://drive.google.com/drive/folders/abc","https://drive.google.com.evil.net/drive/folders/abc","https://drive.google.com/file/d/a"):
            with self.assertRaises(ValueError):sources.drive_id(bad)
    def test_renderer(self):
        self.assertTrue(gpu.renderer_ok("ANGLE (NVIDIA GeForce RTX 3050)"))
        self.assertFalse(gpu.renderer_ok("NVIDIA SwiftShader"));self.assertFalse(gpu.renderer_ok("Intel GPU"))
    def test_frame_sampling(self):
        self.assertEqual(catalog.frame_times(0.01,4,80),[0])
        self.assertLessEqual(len(catalog.frame_times(3600,4,80)),80)
    def test_registry(self):
        data=read(ROOT/"registry/upstreams.json")["entries"]; ids={x["id"] for x in data}
        self.assertEqual(len(ids),len(data))
        for row in data:self.assertTrue(row["repository"].startswith("https://github.com/"))
        for k,arr in read(ROOT/"registry/routing.json").items():
            if k!="rules":self.assertTrue(set(arr)<=ids)
class TestWorkflow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/"job"
        with mock.patch("flowcut.plan.project",return_value=self.p):plan.new_project("job")
    def tearDown(self):self.tmp.cleanup()
    def test_stage_invalidation(self):
        plan.mark(self.p,"transcript","passed");plan.mark(self.p,"catalog","passed");plan.mark(self.p,"transcript","passed")
        self.assertEqual(read(self.p/"state.json")["stages"]["catalog"]["status"],"pending")
    def test_stage_bypass_blocked(self):
        with self.assertRaises(ValueError):plan.stage_assets(self.p)
    def test_review_gate_requires_preview(self):
        with self.assertRaises(ValueError):review.review_gate(self.p)
    def test_plan_review_no_fabricated_pass(self):
        p=self.p;write(p/"plan/timeline.json",read(ROOT/"templates/timeline.example.json"))
        write(p/"reports/plan-review.json",{"timeline_sha256":digest(p/"plan/timeline.json"),"direction_sha256":digest(p/"plan/DIRECTION.md"),"asset_plan_sha256":digest(p/"plan/ASSET_PLAN.md"),"verdict":"pass","reviewers":[]})
        with self.assertRaises(ValueError):plan.require_plan_review(p)
    def test_composition_change_detected(self):
        f=self.p/"composition/index.html";f.write_text("hello");before=render.composition_digest(self.p);f.write_text("changed")
        self.assertNotEqual(before,render.composition_digest(self.p))
    def test_stale_render_receipt(self):
        p=self.p;f=p/"preview/preview.mp4";f.write_bytes(b"not a video")
        write(p/"reports/preview-render.json",{"hardware_evidence_verified":False,"final_sha256":digest(f)})
        with self.assertRaises(ValueError):render.verified_receipt(p,"preview",f)
    def test_invalid_hardware_review_blocked(self):
        p=self.p;f=p/"output/final.mp4";f.write_bytes(b"synthetic test bytes")
        write(p/"plan/timeline.json",read(ROOT/"templates/timeline.example.json"))
        log=p/"reports/final-render.log";log.write_text("probe")
        telemetry=p/"reports/final-gpu-telemetry.json";write(telemetry,[])
        write(p/"reports/final-render.json",{"render_log":"reports/final-render.log","render_log_sha256":digest(log),"telemetry_sha256":digest(telemetry),"file":str(f),"final_sha256":digest(f),"composition_sha256":render.composition_digest(p),"timeline_sha256":digest(p/"plan/timeline.json"),"gpu_requested":True,"doctor":{"passed":True},"nvenc_activity_observed":False,"gpu_activity_observed":False,"software_fallback_log_lines":[]})
        with self.assertRaises(ValueError):render.verify_hardware(p,"final")
if __name__=="__main__":unittest.main()
