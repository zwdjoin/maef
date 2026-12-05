import importlib.util, json, multiprocessing as mp, os, subprocess, sys, tempfile
from pathlib import Path
bench_path=Path(__file__).with_name('bench_storage.py')
spec=importlib.util.spec_from_file_location('bench',bench_path); b=importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
results=[]
for backend,points in [('global-json',['json-after-temp-write','json-after-replace']),('task-json',['task-json-after-temp-write','task-json-after-replace']),('sqlite',['sqlite-before-commit','sqlite-after-commit'])]:
 for point in points:
  with tempfile.TemporaryDirectory(prefix='maef-v03-crash-') as td:
   root=Path(td); {'global-json':b.init_global,'task-json':b.init_shards,'sqlite':b.init_sqlite}[backend](root,3)
   code=f"import importlib.util; s=importlib.util.spec_from_file_location('b',{str(bench_path)!r}); b=importlib.util.module_from_spec(s); s.loader.exec_module(b); b.update('{backend}',__import__('pathlib').Path({str(root)!r}),0)"
   env=dict(os.environ,MAEF_BENCH_CRASH_POINT=point)
   p=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True)
   ok,total,_=b.verify(backend,root,3,1)
   want=0 if point.endswith('temp-write') or point.endswith('before-commit') else 1
   results.append({'backend':backend,'point':point,'exit':p.returncode,'record_value':total,'expected_after_restart':want,'pass':p.returncode==77 and total==want})
   # Stale fencing token is rejected without changing the state.
   before=b.verify(backend,root,3,total)[1]
   accepted=b.update(backend,root,0,expected_fence=0)
   after=b.verify(backend,root,3,total)[1]
   results.append({'backend':backend,'point':'stale-fence','accepted':accepted,'before':before,'after':after,'pass':not accepted and before==after})
# Expiry/recovery increments the fence before old and new workers race to update.
# Repeat the same state transition through each isolated backend.
for backend in ('global-json','task-json','sqlite'):
 with tempfile.TemporaryDirectory(prefix='maef-v03-takeover-store-') as store_td:
  root=Path(store_td);{'global-json':b.init_global,'task-json':b.init_shards,'sqlite':b.init_sqlite}[backend](root,3)
  b.set_fence(backend,root,0,2)
  ctx=mp.get_context('fork');start=ctx.Event();queue=ctx.Queue()
  processes=[ctx.Process(target=b.race_update,args=(backend,str(root),token,start,queue)) for token in (1,2)]
  for process in processes:process.start()
  start.set(); observed=[queue.get(timeout=10) for _ in processes]
  for process in processes:process.join(10)
  by_token={item['token']:item['accepted'] for item in observed};ok,total,_=b.verify(backend,root,3,1)
  results.append({'backend':backend,'point':'expired-lease-takeover-race','workers':2,'released_by_shared_start_event':True,
                  'attempts':sorted(observed,key=lambda item:item['attempt_started_ns']),
                  'worker_exit_codes':[process.exitcode for process in processes],
                  'old_token_1_accepted':by_token[1],'new_token_2_accepted':by_token[2],
                  'value_after_race':total,'one_current_write':ok,
                  'pass':by_token=={1:False,2:True} and total==1 and ok and all(process.exitcode==0 for process in processes)})
print(json.dumps({'checks':results,'all_pass':all(x['pass'] for x in results)},indent=2))
