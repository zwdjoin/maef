import json, pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
CLI=ROOT/'scripts/multi_agent.py'
class FrameworkTests(unittest.TestCase):
 def run_cli(self,*args,ok=True):
  p=subprocess.run([sys.executable,str(CLI),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(p.returncode,0 if ok else 1,p.stdout+p.stderr)
  return p
 def test_two_projects_and_upgrade(self):
  with tempfile.TemporaryDirectory() as d:
   a,b=pathlib.Path(d)/'android',pathlib.Path(d)/'backend'
   self.run_cli('init','--project',a,'--template','embedded')
   self.run_cli('init','--project',b,'--template','standard')
   self.run_cli('validate','--project',a)
   self.run_cli('validate','--project',b)
   self.assertNotEqual(json.loads((a/'.multi-agent/project.json').read_text())['project']['type'],json.loads((b/'.multi-agent/project.json').read_text())['project']['type'])
   (a/'logs'/'events.jsonl').write_text('{"test":"only_a"}\n')
   self.run_cli('upgrade','--project',b)
   self.assertFalse((b/'logs/events.jsonl').exists())
   self.assertTrue((a/'logs/events.jsonl').exists())
   self.run_cli('init','--project',a,'--template','embedded',ok=False)
   config=a/'.codex/config.toml'
   config.write_text(config.read_text()+'\n# user modification\n')
   self.run_cli('upgrade','--project',a,ok=False)
   self.run_cli('validate','--project',a,ok=False)
if __name__=='__main__':unittest.main()
