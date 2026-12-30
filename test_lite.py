import json
from pathlib import Path
import io
import sys
import threading
import unittest
from unittest.mock import patch
import urllib.request
import urllib.error

sys.path.insert(0,str(Path(__file__).resolve().parent))
import assistant,desktop,lite,project

class BrowserTests(unittest.TestCase):
    def setUp(self):
        self.calls=[]
        self.response='ok'
        def fake(path,data=None,**kwargs):
            if path=='/api/tags':
                output={'models':[{'name':'qwen3.5:9b'},{'name':'qwen3.5:4b'},{'name':'qwen3.5:2b'}]}
            else:
                self.assertEqual(path,'/api/chat')
                self.calls.append(data)
                output={'done':True,'message':{'content':self.response}}
            return io.BytesIO(json.dumps(output).encode())
        for name,value in [('capabilities',{'vision','thinking','tools'}),('local_request',fake)]:
            stub=patch.object(assistant,name,side_effect=value if callable(value) else None,return_value=value)
            stub.start()
            self.addCleanup(stub.stop)
        self.srv=desktop.ThreadingHTTPServer(('127.0.0.1',0),desktop.LiteApp)
        threading.Thread(target=self.srv.serve_forever,kwargs={'poll_interval':0.03},daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.addr='http://127.0.0.1:%d/'%self.srv.server_port
    def query(self,path='chat',body=None):
        headers={'X-Local-Chat':'1','Content-Type':'application/json'}
        req=urllib.request.Request(self.addr+path,headers=headers,data=None if body is None else json.dumps(body).encode())
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=10) as r:return r.read()
    def ask(self,prompt,**kw):
        return json.loads(self.query(body=dict(prompt=prompt,**kw)).splitlines()[-1])
    def test_interface(self):
        home=self.query('').decode()
        self.assertIn('Browser Lite',home)
        self.assertIn('Record voice',home)
        for value in ['id="deep"','id="online"','id="fullMenu"','id="chooseModel"']:
            self.assertNotIn(value,home)
        self.assertNotIn('plan-chat',self.query('app.js').decode())
        self.assertEqual(self.query('lite-ping'),b'')
        stats=json.loads(self.query('info'))
        self.assertEqual(stats['installed'],list(lite.MODELS))
        self.assertEqual(stats['model'],'qwen3.5:4b')
    def test_routes(self):
        for path in ('plan-chat','get-9b','model-start'):
            with self.assertRaises(urllib.error.HTTPError) as caught:self.query(path,{'prompt':'hello'})
            self.assertEqual(caught.exception.code,403)
        for prompt in ('/million hi','/deep hi','/check hi','/review hi','/fast /million hi'):
            self.assertEqual(self.ask(prompt)[0],'error')
        self.assertEqual(self.ask('hi',deep=True)[0],'error')
        self.assertEqual(self.ask('hi',online=True)[0],'error')
        self.assertFalse(self.calls)
    def test_limits_and_no_escalation(self):
        self.assertEqual(self.ask('hello',preferred='qwen3.5:9b',history=[['turn'+str(i),'hi'] for i in range(25)]),['done','ok'])
        self.assertEqual(len(self.calls),1)
        p=self.calls[0]
        self.assertFalse(p['think'])
        self.assertNotIn('tools',p)
        self.assertEqual(p['model'],'qwen3.5:4b')
        self.assertEqual(p['options']['num_ctx'],4096)
        self.assertEqual(p['options']['num_predict'],512)
        self.assertEqual(len(p['messages']),6)
        self.assertEqual(p['messages'][1]['content'],'turn23')
        self.assertEqual(self.ask('write a python script',preferred='qwen3.5:2b'),['done','ok'])
        self.assertEqual(self.calls[-1]['options']['num_predict'],768)
        self.assertEqual(self.calls[-1]['model'],'qwen3.5:2b')
    def test_single_pass(self):
        self.response='5*6 = 23'
        self.assertEqual(self.ask('a math question'),['done',self.response])
        self.assertEqual(len(self.calls),1)
    def test_budget(self):
        src=[{'title':'app.py','text':'x=1\n'*29000+'def cartPrice():return 512\n','url':''}]
        self.assertEqual(self.ask('explain cartPrice',sources=src,history=[['hello'*1000,'world'*1000]]*8,note='x'*10000)[0],'done')
        body=self.calls[0]
        self.assertIn('cartPrice():return 512',body['messages'][-1]['content'])
        self.assertLess(sum(project.tokens(m['content']) for m in body['messages'])+768,4096)
        self.assertEqual(self.ask(' x'*4050)[0],'error')
        self.assertEqual(len(self.calls),1)
    def test_local_commands(self):
        self.assertEqual(self.ask('/calc 2*3'),['done','2*3 = 6'])
        self.assertIn('Syntax OK',self.ask('/lint',sources=[{'title':'a.py','text':'x=1'}])[1])
        self.assertFalse(self.calls)

if __name__=='__main__':unittest.main()
