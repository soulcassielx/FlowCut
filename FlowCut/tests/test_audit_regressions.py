"""Regression tests for integration faults found in the complete package audit."""
import os, tempfile, unittest
from pathlib import Path
from unittest import mock
from flowcut import catalog, motion, plan, projectflow, references, render, shared
from flowcut.common import ROOT, read, write, digest

class IntegrationAudit(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name);self.p=self.root/"job"
        self.env=mock.patch.dict(os.environ,{"FLOWCUT_HOME":str(self.root/"shared"),"FLOWCUT_RUNTIME_ID":"v05"})
        self.env.start()
        with mock.patch("flowcut.plan.project",return_value=self.p):
            plan.new_project("job",workflow_version=5)
        references.copy_input(self.p);references.prepare(self.p)
        self.answers=read(ROOT/"templates/project-grill.example.json")
        for key in projectflow.FIELDS:self.answers[key]="Confirmed "+key
        self.answerfile=self.root/"answers.json"
    def tearDown(self):
        self.env.stop();self.temp.cleanup()
    def approve(self,**kw):
        self.answers.update(kw);write(self.answerfile,self.answers)
        return projectflow.approve(self.p,self.answerfile,True)
    def test_profile_discovery_no_collision_or_malformed(self):
        write(shared.home()/"layout.json",{"schema":1})
        write(shared.profiles_dir()/"documentary.json",{"id":"documentary","status":"approved","description":"Collision"})
        write(shared.profiles_dir()/"bad.json",{"id":"bad","status":"approved","description":"Invalid"})
        profiles={x["id"]:x for x in projectflow.list_styles()}
        self.assertEqual(len(profiles),9);self.assertNotIn("bad",profiles)
        self.assertEqual(profiles["documentary"]["style_mode"],"builtin")
        self.assertEqual(profiles["github-clean-product"]["style_mode"],"saved")
        with self.assertRaises(ValueError):self.approve(style_mode="saved",style_id="documentary")
    def test_canvas_binding_and_reapproval(self):
        self.approve(style_id="how-things-work",aspect="9:16")
        cfg=read(self.p/"project.json");self.assertEqual((cfg["canvas"]["width"],cfg["canvas"]["height"]),(1080,1920))
        self.assertTrue(self.approve()["unchanged"])
        cfg["canvas"]["width"]=1920;write(self.p/"project.json",cfg)
        with self.assertRaises(ValueError):projectflow.require_ready(self.p)
        self.approve();self.assertEqual(projectflow.require_ready(self.p)["canvas"]["width"],1080)
    def test_exact_profile_ids_map_to_motion_families(self):
        self.assertEqual(motion.search(style="github-clean-product"),motion.search(style="tech"))
        profile=projectflow.builtin_styles()["how-things-work"]
        self.assertTrue(motion.search(style="how-things-work"))
        self.assertEqual(motion.search(style="how-things-work"),motion.search(style=profile["family"]))
    def test_new_file_sidecar_and_rights_invalidate_catalog(self):
        root=self.p/"input/footage";f=root/"fixture.png";f.write_bytes(b"sample only")
        cat={"source_inventory":catalog.source_inventory(self.p)}
        catalog.require_inventory(self.p,cat)
        write(f.with_suffix(".png.json"),{"rights":"owned"})
        with self.assertRaises(ValueError):catalog.require_inventory(self.p,cat)
        cat["source_inventory"]=catalog.source_inventory(self.p)
        write(self.p/"analysis/rights-approvals.json",{"test":{"rights":"owned"}})
        with self.assertRaises(ValueError):catalog.require_inventory(self.p,cat)
        cat["source_inventory"]=catalog.source_inventory(self.p)
        (root/"new.png").write_bytes(b"new fixture")
        with self.assertRaises(ValueError):catalog.require_inventory(self.p,cat)
    def test_drive_requires_both_policy_flags(self):
        import flowcut.catalog as c
        original=c.read
        def fake(path):
            if Path(path).name=="google-drive.json":return {"mode":"local","local_folder":str(self.root),"read_only":False,"authorized_assets_only":True}
            return original(path)
        with mock.patch.object(c,"read",side_effect=fake):
            with self.assertRaises(ValueError):catalog.roots_for(self.p)
    def test_identical_hashed_recheck_preserves_downstream(self):
        plan.mark(self.p,"direction","passed",{"sha256":["a","b"]})
        plan.mark(self.p,"timeline","passed",{"timeline_sha256":"hash","time":"first","passed":True})
        plan.mark(self.p,"preview","passed",{"receipt":"fixture"})
        plan.mark(self.p,"direction","passed",{"sha256":["a","b"]})
        plan.mark(self.p,"timeline","passed",{"timeline_sha256":"hash","time":"second","passed":True})
        self.assertEqual(read(self.p/"state.json")["stages"]["preview"]["status"],"passed")
        plan.mark(self.p,"direction","passed",{"sha256":["changed","b"]})
        self.assertEqual(read(self.p/"state.json")["stages"]["preview"]["status"],"pending")
    def test_missing_pinned_launcher_never_falls_back_to_wrapper(self):
        write(shared.home()/"layout.json",{"schema":1})
        f=shared.upstream_path()/"hyperframes/skills/hyperframes/scripts/plugin-cli.mjs"
        f.parent.mkdir(parents=True);f.write_text("// fixture")
        with self.assertRaisesRegex(RuntimeError,"no implicit npm fetch"):render.hyperframes_command()
    def test_cached_embedding_does_not_load_model(self):
        import hashlib,json
        from PIL import Image
        from flowcut.common import settings
        f=self.p/"input/footage"/"test.png";Image.new("RGB",(8,8)).save(f)
        cfg=settings();key=json.dumps({"sha256":digest(f),"kind":"visual","limits":cfg["index"],"model":cfg["gpu"]["clip_model"],"schema":1},sort_keys=True)
        cache=self.root/"embeddings";write(cache/(hashlib.sha256(key.encode()).hexdigest()+".json"),{"samples":[{"time":0,"vector":[1.0]}],"media":{"width":8,"height":8}})
        with mock.patch("flowcut.catalog.require_gpu"),mock.patch("flowcut.shared.cache_path",return_value=cache),mock.patch("flowcut.catalog.Embedding") as model:
            result=catalog.index_assets(self.p);self.assertEqual(result["assets"],1);self.assertEqual(result["errors"],[]);model.assert_not_called()
    def test_shared_initialize_recovers_missing_pack_only(self):
        # Small genuine starter pack; mock root to avoid copying 2,732 assets.
        import shutil
        source=ROOT/"asset-library/resource-cache/poly-marble_01"
        fake=self.root/"bundle";pack=fake/"asset-library/resource-cache"/source.name
        shutil.copytree(source,pack)
        with mock.patch("flowcut.shared.ROOT",fake):
            a=shared.initialize();self.assertEqual(a["seeded_packs"],1)
            b=shared.initialize();self.assertEqual(b["seeded_packs"],0)
            shutil.rmtree(shared.home()/"cache/resources"/source.name)
            c=shared.initialize();self.assertEqual(c["seeded_packs"],1)
    def test_installed_runtime_requires_its_python(self):
        write(shared.home()/"layout.json",{"schema":1})
        write(shared.runtime()/"install-receipt.json",{"test":True})
        with self.assertRaisesRegex(ValueError,"runtime Python"):shared.ensure_project_runtime(self.p)

if __name__=="__main__":unittest.main()
