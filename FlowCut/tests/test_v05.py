import tempfile, unittest, os, copy, subprocess, sys
from pathlib import Path
from unittest import mock
from flowcut import plan, projectflow, shared, motion, references, reviewpolicy, research
from flowcut.common import ROOT, read,write,digest

class V05(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.env=mock.patch.dict(os.environ,{"FLOWCUT_HOME":str(self.root/'shared'),"FLOWCUT_RUNTIME_ID":"v05"});self.env.start()
        self.p=self.root/'job'
        with mock.patch('flowcut.plan.project',return_value=self.p):plan.new_project('job',workflow_version=5)
        references.copy_input(self.p);references.prepare(self.p);motion.snapshot(self.p)
        self.answers=read(ROOT/'templates/project-grill.example.json')
        for field in projectflow.FIELDS:self.answers[field]='A real, confirmed choice for '+field
        self.answerfile=self.root/'answers.json';write(self.answerfile,self.answers)
    def tearDown(self):self.env.stop();self.tmp.cleanup()
    def approve(self,mode='standard',**kw):
        self.answers.update(review_mode=mode,**kw);write(self.answerfile,self.answers)
        return projectflow.approve(self.p,self.answerfile,True)
    def test_pending_every_project(self):
        self.assertEqual(projectflow.begin(self.p)['status'],'needs_confirmation')
        with self.assertRaises(ValueError):references.require_ready(self.p)
        with self.assertRaises(ValueError):projectflow.approve(self.p,self.answerfile,False)
        self.approve();self.assertEqual(projectflow.begin(self.p)['status'],'approved')
        self.assertEqual(projectflow.resume(self.p)['next_stage'],'intake')
        other=self.root/'other'
        with mock.patch('flowcut.plan.project',return_value=other):plan.new_project('other',workflow_version=5)
        references.copy_input(other);references.prepare(other)
        self.assertEqual(projectflow.begin(other)['status'],'needs_confirmation')
    def test_forbid_placeholder(self):
        write(self.answerfile,read(ROOT/'templates/project-grill.example.json'))
        with self.assertRaises(ValueError):projectflow.approve(self.p,self.answerfile,True)
    def test_reference_required(self):
        u='https://youtu.be/476f-Ymd5cA';(self.p/'input/reference.md').write_text('## Active references\n- '+u+'\n');references.prepare(self.p)
        with self.assertRaises(ValueError):self.approve()
        with self.assertRaises(ValueError):self.approve(reference_observations=[{'url':u,'access':'unavailable','limitations':'not accessible'}])
        self.approve(reference_observations=[{'url':u,'access':'unavailable','limitations':'not accessible'}],fallback_reason='User approved original documentary look')
        self.assertEqual(projectflow.begin(self.p)['status'],'approved')
    def test_stale_reference_needs_grill(self):
        self.approve();(self.p/'input/reference.md').write_text('## Active references\n- https://youtu.be/new\n')
        with self.assertRaises(ValueError):references.require_ready(self.p)
        self.assertEqual(projectflow.resume(self.p)['next_stage'],'project_grill')
    def test_saved_style_nonoverwrite(self):
        obj={'id':'testfilm','status':'approved','description':'Original paper motion','techniques':['Original photo depth'],'references':[],'preview_evidence':'Original sample inspected'}
        f=self.root/'style.json';write(f,obj)
        with self.assertRaises(ValueError):projectflow.save_style(f)
        # Use a scoped shared path so no actual user library writes on the test machine.
        with mock.patch('flowcut.shared.profiles_dir',return_value=self.root/'styles'):
            projectflow.save_style(f,True)
            obj['description']='Different style';write(f,obj)
            with self.assertRaises(ValueError):projectflow.save_style(f,True)
    def test_runtime_pin(self):
        shared.ensure_project_runtime(self.p)
        with mock.patch.dict(os.environ,{'FLOWCUT_RUNTIME_ID':'v06'}):
            with self.assertRaises(ValueError):shared.ensure_project_runtime(self.p)
    def test_no_automatic_review_budget(self):
        for mode,budget in projectflow.MODES.items():
            self.approve(mode);self.assertEqual(projectflow.require_ready(self.p)['reviewer_budget'],budget)
    def timeline(self):
        t=read(ROOT/'templates/timeline.example.json')
        state={'anchor':'line-end','x':.5,'y':.5,'scale':1,'direction':'right'}
        for i,s in enumerate(t['shots']):s['motion']={'recipe_id':'doc.timeline','entry':copy.deepcopy(state),'exit':copy.deepcopy(state),'bridge_to_next':{'type':'match' if i==0 else 'end','reason':'Connect related facts' if i==0 else 'Conclude'}}
        return t
    def test_continuity_and_expensive_gate(self):
        self.approve();t=self.timeline();self.assertEqual(motion.validate(self.p,t)[0],[])
        t['shots'][1]['motion']['entry']['x']=.9
        self.assertTrue(any('discontinuity' in e for e in motion.validate(self.p,t)[0]))
        t=self.timeline();t['shots'][0]['motion']['recipe_id']='cinema.hero'
        self.assertTrue(any('high-cost' in e for e in motion.validate(self.p,t)[0]))
        self.assertTrue(any('plate' in e for e in motion.validate(self.p,t)[0]))
    def test_motion_staging(self):
        motion.stage(self.p);motion.verify_staged(self.p)
        (self.p/'composition/flowcut-motion/motion.mjs').write_text('bad')
        with self.assertRaises(ValueError):motion.verify_staged(self.p)
    def make_report(self, phase, mode, ids):
        domains=list(reviewpolicy.DOMAIN[phase]);hashes={'hash':'actual-test-fixture'}
        def actor():return {'verdict':'pass','domains':domains,'summary':'Test fixture only','evidence_checked':['fixture'],'findings':[],'playback_checked':True,'browser_gpu_evidence':'fixture','nvenc_evidence':'fixture'}
        r={'phase':phase,'review_mode':mode,'verdict':'pass','hashes':hashes,'editor_check':actor(),'reviewers':[{**actor(),'agent_run_id':i,'independent_context':True} for i in ids],'findings':[]};write(reviewpolicy.path(self.p,phase),r);return r,hashes
    def test_quick_no_independent(self):
        self.approve('quick');r,h=self.make_report('plan','quick',[]);self.assertTrue(reviewpolicy.check(self.p,'plan',h)['passed'])
        r['editor_check']['summary']='';write(reviewpolicy.path(self.p,'plan'),r)
        with self.assertRaises(ValueError):reviewpolicy.check(self.p,'plan',h)
    def test_standard_budget_and_context_reuse(self):
        self.approve('standard');_,h=self.make_report('plan','standard',['agent-a']);reviewpolicy.check(self.p,'plan',h)
        _,h=self.make_report('preview','standard',['agent-b'])
        with self.assertRaises(ValueError):reviewpolicy.check(self.p,'preview',h)
        r,h=self.make_report('preview','standard',['agent-a']);reviewpolicy.check(self.p,'preview',h)
        r['editor_check']['playback_checked']=False;write(reviewpolicy.path(self.p,'preview'),r)
        with self.assertRaises(ValueError):reviewpolicy.check(self.p,'preview',h)
    def test_deep_caps_and_stale(self):
        self.approve('deep');r,h=self.make_report('plan','deep',['agent-a','agent-b']);reviewpolicy.check(self.p,'plan',h)
        with self.assertRaises(ValueError):reviewpolicy.check(self.p,'plan',{'changed':True})
        _,h=self.make_report('plan','deep',['agent-a','agent-b','agent-c'])
        with self.assertRaises(ValueError):reviewpolicy.check(self.p,'plan',h)
    def test_bound_reviewer_reused_during_plan_repair(self):
        self.approve("standard");_,h=self.make_report("plan","standard",["reviewer-1"]);result=reviewpolicy.check(self.p,"plan",h);reviewpolicy.bind_plan(self.p,result)
        _,h=self.make_report("plan","standard",["reviewer-2"])
        with self.assertRaises(ValueError):reviewpolicy.check(self.p,"plan",h)
    def test_bound_reviewer_cannot_drift_at_preview(self):
        self.approve("standard");_,h=self.make_report("plan","standard",["reviewer-1"]);reviewpolicy.bind_plan(self.p,reviewpolicy.check(self.p,"plan",h))
        self.make_report("plan","standard",["reviewer-2"])
        _,h=self.make_report("preview","standard",["reviewer-2"])
        with self.assertRaises(ValueError):reviewpolicy.check(self.p,"preview",h)
    def test_unresolved_finding(self):
        self.approve('standard');r,h=self.make_report('plan','standard',['agent-a']);r['findings']=[{'severity':'major','status':'open'}];write(reviewpolicy.path(self.p,'plan'),r)
        with self.assertRaises(ValueError):reviewpolicy.check(self.p,'plan',h)
    def test_resume_transcript_change(self):
        self.approve();voice=self.p/'input/voiceover/voice.wav';voice.write_bytes(b'original fixture');write(self.p/'analysis/transcript.json',{'source':str(voice),'sha256':digest(voice)})
        plan.mark(self.p,'intake','passed');plan.mark(self.p,'transcript','passed');self.assertEqual(projectflow.resume(self.p)['next_stage'],'catalog')
        voice.write_bytes(b'changed');self.assertEqual(projectflow.resume(self.p)['next_stage'],'transcript')
    def test_update_candidate_does_not_switch(self):
        write(shared.home()/'layout.json',{'schema':1});write(shared.home()/'active.json',{'runtime_id':'v05'})
        result=shared.prepare_update('v06');self.assertEqual(result['active_unchanged'],'v05')
        with self.assertRaises(ValueError):shared.promote('v06')
        self.assertEqual(read(shared.home()/'active.json')['runtime_id'],'v05')
    def test_legacy_runtime_selection(self):
        write(shared.home()/'layout.json',{'schema':1})
        self.assertTrue(shared.configured())
        with mock.patch.dict(os.environ,{'FLOWCUT_LEGACY_LOCAL':'1'}):self.assertFalse(shared.configured())

if __name__=='__main__':unittest.main()
