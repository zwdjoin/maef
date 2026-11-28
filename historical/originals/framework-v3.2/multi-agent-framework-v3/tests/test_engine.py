import pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
CLI=ROOT/'scripts/multi_agent.py'

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=pathlib.Path(self.tmp.name)/'alpha'
        subprocess.run([sys.executable,str(CLI),'init','--project',str(self.p)],check=True,capture_output=True)
        self.e=self.p/'.multi-agent/bin/engine.py'
        subprocess.run(['git','init','-q',str(self.p)],check=True)
        subprocess.run(['git','-C',str(self.p),'config','user.email','ci@example.com'],check=True)
        subprocess.run(['git','-C',str(self.p),'config','user.name','CI'],check=True)
        subprocess.run(['git','-C',str(self.p),'add','.'],check=True)
        subprocess.run(['git','-C',str(self.p),'commit','-qm','initial'],check=True)
    def cmd(self,*a,ok=True):
        r=subprocess.run([sys.executable,str(self.e),'--project',str(self.p),*a],capture_output=True,text=True)
        if ok:self.assertEqual(r.returncode,0,r.stderr)
        else:self.assertNotEqual(r.returncode,0,r.stdout)
        return r
    def test_transitions_and_audit(self):
        self.cmd('create','TASK-1','--requirement','REQ-1','--scope','src/**')
        self.cmd('transition','TASK-1','VERIFIED','--agent','tester',ok=False)
        self.cmd('transition','TASK-1','READY','--agent','developer',ok=False)
        self.cmd('transition','TASK-1','READY','--agent','requirements',ok=False)
        items=[('READY','requirements',{'requirements':'docs/req.md','acceptance':'docs/accept.md'}),('DESIGNED','architect',{'design':'docs/design.md'}),('IMPLEMENTED','developer',{'commit':'docs/commit.txt','build':'reports/build.txt'}),('VERIFIED','tester',{'test':'reports/test.txt'}),('REVIEWED','reviewer',{'review':'reports/review.txt'}),('MERGED','integration',{'merge_commit':'docs/merged.txt','integration':'reports/int.txt'}),('ACCEPTED','integration',{'acceptance_report':'reports/accepted.txt'})]
        for state,agent,proof in items:
            args=['transition','TASK-1',state,'--agent',agent]
            for kind,path in proof.items():
                f=self.p/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_text('verified artifact')
                args+=['--evidence',f'{kind}={path}']
            if state in ('MERGED','ACCEPTED'):
                self.cmd(*args,ok=False)
                args+=['--approval',('merge' if state=='MERGED' else 'acceptance')+'=reviewer@example.com']
            self.cmd(*args)
        self.cmd('quality','--require-accepted')
        self.assertTrue((self.p/'logs/agents/events.jsonl').exists())
        self.cmd('run','--agent','developer','TASK-1','--',sys.executable,'-c','print(42)')
        self.assertTrue(any((self.p/'reports/commands').glob('*.log')))
    def test_worktree_scope(self):
        self.cmd('create','TASK-2','--requirement','REQ-1','--scope','src/**')
        f=self.p/'docs/req.txt';f.parent.mkdir(exist_ok=True);f.write_text('x')
        g=self.p/'docs/acc.txt';g.write_text('x')
        self.cmd('transition','TASK-2','READY','--agent','requirements','--evidence','requirements=docs/req.txt','--evidence','acceptance=docs/acc.txt')
        subprocess.run(['git','-C',str(self.p),'add','.'],check=True)
        subprocess.run(['git','-C',str(self.p),'commit','-qm','record requirement gate'],check=True)
        self.cmd('worktree-create','TASK-2')
        wt=self.p.parent/'alpha-worktrees/TASK-2'
        (wt/'src').mkdir();(wt/'src/foo.txt').write_text('okay')
        subprocess.run(['git','-C',str(wt),'add','.'],check=True)
        subprocess.run(['git','-C',str(wt),'commit','-qm','add'],check=True)
        self.cmd('worktree-check','TASK-2','--base','HEAD')
        (wt/'bad.txt').write_text('not allowed')
        subprocess.run(['git','-C',str(wt),'add','.'],check=True)
        subprocess.run(['git','-C',str(wt),'commit','-qm','out of scope'],check=True)
        self.cmd('worktree-check','TASK-2','--base','HEAD',ok=False)
if __name__=='__main__':unittest.main()
