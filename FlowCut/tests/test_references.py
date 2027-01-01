import tempfile, unittest
from pathlib import Path
from unittest import mock
from flowcut import plan, references, research
from flowcut.common import ROOT, read, write

class TestReferences(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.p=self.root/"job"
        with mock.patch("flowcut.plan.project",return_value=self.p):
            plan.new_project("job")
        (self.root/"config").mkdir()
        (self.root/"style-profiles").mkdir()
        self.file=self.p/"input/reference.md"
        self.file.write_text("# References\n## Active references\n<!-- - https://youtu.be/example -->\n",encoding="utf-8")
        self.pref=self.root/"config/preferences.json"
        write(self.pref,{"status":"approved","preferred_styles":[]})
        self.patcher=mock.patch("flowcut.references.ROOT",self.root); self.patcher.start()
    def tearDown(self):
        self.patcher.stop(); self.tmp.cleanup()
    def test_comment_and_saved_preferences(self):
        self.assertEqual(references.links(self.file),[])
        r=references.prepare(self.p)
        self.assertEqual(r["route"],"grill-me")
        self.assertEqual(read(self.p/"analysis/reference-selection.json")["mode"],"saved-grill-me")
        references.require_ready(self.p)
    def test_unconfirmed_preferences_blocks(self):
        write(self.pref,{"status":"pending_grill_me"})
        self.assertEqual(references.prepare(self.p)["route"],"onboarding")
        with self.assertRaises(ValueError): references.select(self.p)
        write(self.pref,{"status":"approved"})
        self.assertEqual(references.prepare(self.p,True)["route"],"grill-me")
        references.require_ready(self.p)
    def test_reference_route_and_style(self):
        url="https://youtu.be/476f-Ymd5cA"
        self.file.write_text("## Active references\n- "+url+"\n- "+url+"\n")
        r=references.prepare(self.p)
        self.assertEqual(r["links"],[url])
        with self.assertRaises(ValueError): references.require_ready(self.p)
        write(self.root/"style-profiles/film.json",{"id":"film","status":"observed","description":"Original documentary look","techniques":["Layered visuals"],"references":[{"url":url,"access":"partial","observations":["Chapter card"],"limitations":"No audio observed"}]})
        references.select(self.p,"film")
        references.require_ready(self.p)
        prior=research.match_fingerprint(self.p)
        self.file.write_text("## Active references\n- https://youtu.be/new\n")
        self.assertNotEqual(prior,research.match_fingerprint(self.p))
        with self.assertRaises(ValueError):references.require_ready(self.p)
        references.prepare(self.p)
        with self.assertRaises(ValueError):references.select(self.p,"film")
    def test_fallback_requires_reason(self):
        self.file.write_text("## Active references\n- https://youtu.be/example\n")
        references.prepare(self.p)
        with self.assertRaises(ValueError):references.select(self.p)
        references.select(self.p,fallback_reason="The page could not be viewed.")
        references.require_ready(self.p)
    def test_style_path_escape(self):
        references.prepare(self.p)
        with self.assertRaises(ValueError): references.select(self.p,"../private")
    def test_simple_status(self):
        self.assertEqual(len(references.simple_status(self.p)),len(plan.STAGES))
    def test_invalid_active_reference(self):
        self.file.write_text("## Active references\n- http://example.com\n")
        with self.assertRaises(ValueError): references.links(self.file)
