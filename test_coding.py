import io
import json
import unittest
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import assistant as app
from quality import check_answer
import project

def source(title,text):
    return dict(title=title,text=text,url='')

def stream(value):
    return io.BytesIO(json.dumps(value).encode())

class CodingTests(unittest.TestCase):
    def setUp(self):
        self.events=[]
        self.docs=[source('lib/fees.py','def compute_fee(cart):\n    return cart.price - 1\n'),
                   source('src/sale.py','def total_due(cart):\n    return compute_fee(cart)\n'),
                   source('tests/test_sale.py','def test_zero():\n    assert total_due(Empty()) == 0\n')]
        for key in ('local_request','ensure_ollama','search_web','fetch_page'):
            p=patch.object(app,key,side_effect=AssertionError('Network blocked'))
            p.start()
            self.addCleanup(p.stop)
    def ask(self,q,docs=None):
        return app.respond(q,[],self.docs if docs is None else docs,None,'',False,lambda k,v:self.events.append((k,v)))[0]
    def test_inspection(self):
        self.assertIn('lib/fees.py:1',self.ask('/find compute_fee'))
        self.assertIn('src/sale.py:1',self.ask('/symbols total_due'))
        self.assertIn('Line 1',self.ask('/lint',[source('failure.py','def bad(:')]))
        self.assertIn('Syntax OK',self.ask('/lint',[source('file.py','raise RuntimeError("never execute")')]))
        self.assertIn('Line 1',self.ask('/lint',[source('file.json','{"bad":}')] ))
    def test_code_validation(self):
        fence=chr(96)*3
        self.assertTrue(check_answer(fence+'json\n{a:}\n'+fence,0))
        patchtext=fence+'diff\n--- a/lib/fees.py\n+++ b/lib/fees.py\n@@ -2 +2 @@\n-    return cart.price - 9\n+    return 0\n'+fence
        self.assertTrue(project.patch_issues(patchtext,self.docs))
        self.assertFalse(project.patch_issues(patchtext.replace('- 9','- 1'),self.docs))
        with patch.object(app,'generate',side_effect=[(patchtext,[],False),(patchtext.replace('- 9','- 1'),[],False)]) as g:
            result=self.ask('/code provide a patch')
            self.assertEqual(g.call_count,2)
            self.assertIn('does not match',g.call_args.args[0][-1]['content'])
            self.assertIn('- 1',result)
    def test_project_budget(self):
        with self.assertRaises(ValueError):project.measure([source('a','ok')]*1001)
        with self.assertRaises(ValueError):project.measure([source('a','\x00')])
        with self.assertRaises(ValueError):project.measure([source('a','x'*16000001)])
    def test_full_reject_native(self):
        with patch.object(app,'ensure_ollama'),patch.object(app,'local_request',return_value=stream({'model_info':{'general.architecture':'qwen35','qwen35.context_length':262144}})) as req:
            with self.assertRaisesRegex(ValueError,'1,000,000'):
                self.ask('/million debug')
            self.assertEqual(req.call_count,1)
    def test_full_reject_remote_and_unallocated(self):
        meta={'general.architecture':'fake','fake.context_length':1048576}
        with patch.object(app,'ensure_ollama'),patch.object(app,'local_request',return_value=stream({'model_info':meta,'remote_host':'remote'})) as req:
            with self.assertRaises(ValueError):self.ask('/million debug')
            self.assertEqual(req.call_count,1)
        with patch.object(app,'ensure_ollama'),patch.object(app,'local_request',side_effect=[stream({'model_info':meta}),stream({'done':True}),stream({'models':[{'model':app.MILLION_MODEL,'context_length':131072}]})]) as req:
            with self.assertRaisesRegex(ValueError,'did not confirm'):self.ask('/million debug')
            self.assertEqual(req.call_args_list[1].args[1]['messages'],[])
    def test_full_simulated(self):
        meta={'general.architecture':'fake','fake.context_length':1048576}
        data=[stream({'model_info':meta}),stream({'done':True}),stream({'models':[{'model':app.MILLION_MODEL,'context_length':1000000}]}),stream({'done':True,'message':{'content':'mock'}})]
        with patch.object(app,'ensure_ollama'),patch.object(app,'capabilities',return_value=set()),patch.object(app,'local_request',side_effect=data) as req:
            docs=self.docs+[source('big.py','START_MARKER\n'+'hello\n'*220000+'END_MARKER')]
            self.assertEqual(self.ask('/million debug',docs),'mock')
            body=req.call_args.args[1]
            self.assertEqual(body['options']['num_ctx'],1000000)
            self.assertFalse(body['truncate'] or body['shift'])
            self.assertIn('END_MARKER',body['messages'][-1]['content'])
            self.assertIn('START_MARKER',body['messages'][-1]['content'])
    def test_end_to_end_million(self):
        if project.tokenizer() is None:self.skipTest('Qwen tokenizer needed')
        docs=[source(f'lib/filler{i}.py','answer = 1\n'*2000) for i in range(90)]
        docs.extend(self.docs)
        n=project.measure(docs)['tokens']
        docs.insert(0,source('fill.txt',' x'*(1000000-n)))
        self.assertEqual(project.measure(docs)['tokens'],1000000)
        with self.assertRaises(ValueError):project.measure(docs+[source('over.py','x')])
        with patch.object(app,'capabilities',return_value=set()),patch.object(app,'local_request',return_value=stream({'done':True,'message':{'content':'mock'}})) as req:
            self.ask('Why does total_due return the wrong price?',docs)
            body=req.call_args.args[1]
            self.assertEqual(body['options']['num_ctx'],16384)
            content=body['messages'][-1]['content']
            for src in self.docs:self.assertIn(src['title'],content)
            self.assertLess(sum(project.tokens(m['content']) for m in body['messages'])+body['options']['num_predict'],16384)
            self.assertIn('lib/fees.py:2',self.ask('/find cart.price',docs))
    def test_long_question_and_model(self):
        with patch.object(app,'capabilities',return_value=set()),patch.object(app,'generate',return_value=('mock',[],False)) as gen:
            self.ask('/code create a parser',[])
            self.assertEqual(gen.call_args.kwargs['task'],'code')
            self.assertEqual(gen.call_args.kwargs['context'],16384)
            self.ask('hello',[])
            self.assertEqual(gen.call_args.kwargs['context'],8192)
    def test_specific_line(self):
        corpus=[source('app.py','x=1\n'*25000+'def marker(): return 23\n'+'x=2\n'*3000)]
        result=project.select(corpus,'inspect app.py:25001',3600)
        self.assertIn('marker',result[0]['excerpt'])
    def test_static_review(self):
        docs=[source('app.py','# helper\n'*11000+'def accumulate(value, items=[]):\n    items.append(value)\n    return items\n')]
        with patch.object(app,'generate',return_value=('mock',[],False)) as g:
            self.ask('Why do earlier results persist?',docs)
            content=g.call_args.args[0][-1]['content']
            self.assertIn('Line 11001',content)
            self.assertIn('def accumulate',content)
            self.assertIn('mutable default',content)
        self.assertIn('Duplicate dictionary key',self.ask('/lint',[source('dup.py','d={"a":1,"a":2}')]))
        self.assertIn('truthy',self.ask('/lint',[source('test.py','assert (1==2,"bad")')]))
if __name__=='__main__':unittest.main()
