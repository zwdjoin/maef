"""Independent acceptance checks derived from CONTRACT.md, using real local I/O."""
import concurrent.futures
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

from inventory.shared import InventoryError
from inventory.store import InventoryStore

PACKAGE = Path(__file__).resolve().parents[1]


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'stock.json'
        self.store = InventoryStore(self.path)

    def error(self, code, status, call):
        with self.assertRaises(InventoryError) as caught:
            call()
        self.assertEqual((caught.exception.code, caught.exception.status), (code, status))

    def test_create_sort_persist_and_isolate(self):
        self.assertEqual(self.store.list_items(), [])
        self.store.create_item('z', ' Last ', 0)
        self.assertEqual(self.store.create_item('a', ' First ', 3), {'sku':'a','name':'First','quantity':3})
        self.assertEqual([x['sku'] for x in InventoryStore(self.path).list_items()], ['a','z'])
        self.assertEqual(InventoryStore(Path(self.tmp.name)/'other.json').list_items(), [])

    def test_validation_and_failed_updates_preserve_data(self):
        self.store.create_item('x', 'Item', 5)
        original = self.path.read_bytes()
        cases = [(lambda:self.store.create_item('bad sku','Name',1),'INVALID_INPUT',400),
                 (lambda:self.store.create_item('é','Name',1),'INVALID_INPUT',400),
                 (lambda:self.store.create_item('q',' ',1),'INVALID_INPUT',400),
                 (lambda:self.store.create_item('q','Name',True),'INVALID_INPUT',400),
                 (lambda:self.store.create_item('q','Name',-1),'INVALID_INPUT',400),
                 (lambda:self.store.create_item('q','Name',1000000001),'INVALID_INPUT',400),
                 (lambda:self.store.create_item('x','Again',1),'DUPLICATE_SKU',409),
                 (lambda:self.store.adjust_stock('missing',1),'NOT_FOUND',404),
                 (lambda:self.store.adjust_stock('x',-6),'INSUFFICIENT_STOCK',409),
                 (lambda:self.store.adjust_stock('x',True),'INVALID_INPUT',400),
                 (lambda:self.store.adjust_stock('x',0),'INVALID_INPUT',400),
                 (lambda:self.store.adjust_stock('x',1000000000),'INVALID_INPUT',400)]
        for call, code, status in cases:
            with self.subTest(code=code, call=call):
                self.error(code,status,call)
                self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.store.adjust_stock('x',-5)['quantity'],0)

    def test_corrupt_file_never_rebuilt(self):
        bad = b'{broken json'
        self.path.write_bytes(bad)
        self.error('STORAGE_ERROR',500,self.store.list_items)
        self.error('STORAGE_ERROR',500,lambda:self.store.create_item('x','Name',1))
        self.assertEqual(self.path.read_bytes(),bad)

    def test_surrogate_name_rejected_without_mutation(self):
        self.store.create_item('existing','Valid',2)
        before=self.path.read_bytes()
        self.error('INVALID_INPUT',400,lambda:self.store.create_item('SKU',chr(0xD800),1))
        self.assertEqual(self.path.read_bytes(),before)

    def test_corrupt_surrogate_name_is_storage_error(self):
        document={'version':1,'items':{'SKU':{'sku':'SKU','name':chr(0xD800),'quantity':1}}}
        bad=json.dumps(document,ensure_ascii=True).encode('ascii')
        self.path.write_bytes(bad)
        self.error('STORAGE_ERROR',500,self.store.list_items)
        self.assertEqual(self.path.read_bytes(),bad)

    def test_data_filename_matching_other_lock_sidecar_is_independent(self):
        first=InventoryStore(self.path)
        second=InventoryStore(Path(str(self.path)+'.lock'))
        first.create_item('A','Alpha',2)
        second.create_item('B','Beta',3)
        self.assertEqual(first.list_items(),[{'sku':'A','name':'Alpha','quantity':2}])
        self.assertEqual(second.list_items(),[{'sku':'B','name':'Beta','quantity':3}])
        first.adjust_stock('A',1)
        self.assertEqual(second.list_items()[0]['quantity'],3)

    def test_self_referential_symlink_is_invalid_path(self):
        self.path.symlink_to(self.path.name)
        self.error('INVALID_INPUT',400,lambda:InventoryStore(self.path).list_items())
        self.assertTrue(self.path.is_symlink())

    def test_concurrent_instances_no_lost_updates(self):
        self.store.create_item('x','Count',0)
        def increment(_):
            InventoryStore(self.path).adjust_stock('x',1)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(increment,range(80)))
        self.assertEqual(self.store.list_items()[0]['quantity'],80)

    def test_concurrent_processes_no_lost_updates(self):
        self.store.create_item('x','Count',0)
        env=dict(os.environ,PYTHONPATH=str(PACKAGE),PYTHONDONTWRITEBYTECODE='1')
        code='from inventory.store import InventoryStore; import sys; s=InventoryStore(sys.argv[1]); [s.adjust_stock("x",1) for _ in range(15)]'
        processes=[subprocess.Popen([sys.executable,'-c',code,str(self.path)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(4)]
        for p in processes:
            stdout,stderr=p.communicate(timeout=20)
            self.assertEqual(p.returncode,0,(stdout,stderr))
        self.assertEqual(self.store.list_items()[0]['quantity'],60)


class CLITests(unittest.TestCase):
    def test_real_cli_restart_and_error_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'inventory.json'
            env=dict(os.environ,PYTHONPATH=str(PACKAGE),PYTHONDONTWRITEBYTECODE='1')
            def cli(*args, expected=0):
                p=subprocess.run([sys.executable,'-m','inventory','--data',str(path),*args],env=env,text=True,capture_output=True,timeout=10)
                self.assertEqual(p.returncode,expected,(p.stdout,p.stderr))
                return p
            added=cli('add','SKU1','--name','Widget','--quantity','7')
            self.assertEqual(json.loads(added.stdout)['item']['quantity'],7)
            self.assertEqual(added.stderr,'')
            self.assertEqual(json.loads(cli('adjust','SKU1','--delta','-2').stdout)['item']['quantity'],5)
            self.assertEqual(json.loads(cli('list').stdout),{'items':[{'sku':'SKU1','name':'Widget','quantity':5}]})
            failed=cli('adjust','SKU1','--delta','-6',expected=2)
            self.assertEqual(failed.stdout,'')
            self.assertEqual(json.loads(failed.stderr)['error']['code'],'INSUFFICIENT_STOCK')


class HTTPTests(unittest.TestCase):
    def setUp(self):
        from inventory.server import make_server
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'inventory.json'
        self.server=make_server(self.path,port=0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.cleanup)

    def cleanup(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        self.assertFalse(self.thread.is_alive())
        self.tmp.cleanup()

    def request(self, method, path, body=None, raw=None):
        data=raw if raw is not None else json.dumps(body).encode() if body is not None else None
        conn=http.client.HTTPConnection('127.0.0.1',self.server.server_address[1],timeout=5)
        try:
            conn.request(method,path,body=data,headers={'Content-Type':'application/json'})
            res=conn.getresponse(); payload=res.read()
            self.assertIn('application/json',res.getheader('Content-Type'))
            self.assertEqual(int(res.getheader('Content-Length')),len(payload))
            return res.status,json.loads(payload)
        finally: conn.close()

    def test_full_http_lifecycle_and_persistence(self):
        self.assertEqual(self.request('GET','/items'),(200,{'items':[]}))
        status,data=self.request('POST','/items',{'sku':'A','name':'Alpha','quantity':2})
        self.assertEqual(status,201); self.assertEqual(data['item']['sku'],'A')
        self.assertEqual(self.request('POST','/items/A/adjust',{'delta':3}),(200,{'item':{'sku':'A','name':'Alpha','quantity':5}}))
        self.assertEqual(InventoryStore(self.path).list_items(),[{'sku':'A','name':'Alpha','quantity':5}])
        status,data=self.request('POST','/items/A/adjust',{'delta':-6})
        self.assertEqual((status,data['error']['code']),(409,'INSUFFICIENT_STOCK'))
        self.assertEqual(self.request('GET','/items')[1]['items'][0]['quantity'],5)

    def test_invalid_http_inputs(self):
        for raw in [b'{',b'[]',b'null',b'{}',b'{"sku":"A","name":"A","quantity":true}',b'{"sku":"A","name":"A","quantity":1,"extra":1}']:
            with self.subTest(raw=raw):
                status,data=self.request('POST','/items',raw=raw)
                self.assertEqual(status,400);self.assertEqual(data['error']['code'],'INVALID_INPUT')
        status,data=self.request('POST','/items',raw=b'x'*65537)
        self.assertEqual(status,400)
        self.assertEqual(self.request('GET','/unknown')[0],404)
        self.assertEqual(self.request('POST','/items/missing/adjust',{'delta':1})[0],404)

    def test_adjust_errors_and_duplicate_sku(self):
        item={'sku':'B','name':'Beta','quantity':1000000000}
        self.assertEqual(self.request('POST','/items',item)[0],201)
        status,data=self.request('POST','/items',item)
        self.assertEqual((status,data['error']['code']),(409,'DUPLICATE_SKU'))
        for body in [{'delta':True},{'delta':0},{'delta':1},{'delta':-1,'extra':1},{}]:
            with self.subTest(body=body):
                status,data=self.request('POST','/items/B/adjust',body)
                self.assertEqual((status,data['error']['code']),(400,'INVALID_INPUT'))
        self.assertEqual(self.request('GET','/items')[1]['items'][0]['quantity'],1000000000)

    def test_http_surrogate_name_is_rejected_and_server_survives(self):
        raw=json.dumps({'sku':'SKU','name':chr(0xD800),'quantity':1},ensure_ascii=True).encode('ascii')
        status,data=self.request('POST','/items',raw=raw)
        self.assertEqual((status,data['error']['code']),(400,'INVALID_INPUT'))
        self.assertEqual(self.request('GET','/items'),(200,{'items':[]}))

    def test_no_public_binding(self):
        from inventory.server import make_server
        with self.assertRaises((InventoryError,ValueError)):
            server=make_server(self.path,host='0.0.0.0',port=0)
            server.server_close()


if __name__=='__main__': unittest.main()
