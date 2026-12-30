"""Offline unit checks. No model, server, browser, network or subprocess."""
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assistant as app
from local_tools import column_stats, solve_linear
from quality import check_answer, classify, options

TABLE = {"title": "demo.csv", "url": "", "text": "Month,Amount\nJan,1.2\nFeb,2.1\nMar,\n"}


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        for key in ("local_request", "ensure_ollama", "fetch_page", "search_web"):
            p = patch.object(app, key, side_effect=AssertionError("External calls disabled in tests"))
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(app, "capabilities", return_value={"thinking", "tools", "vision"})
        p.start()
        self.addCleanup(p.stop)

    def ask(self, prompt, sources=None, deep=False):
        return app.respond(prompt, [], sources or [], None, "", deep, lambda k,v:self.events.append((k,v)))[0]

    def test_exact_equations(self):
        for prompt, result in (("3(x-5)=2/3","47/9"),("0.2x+0.4=1.0","3"),
                               ("7-x/2 = 11","-8"),("x+2=2","0"),("5=2x","5/2")):
            self.assertIn("x = "+result+"\n",solve_linear(prompt))
        self.assertTrue(solve_linear("x+1=x+1").startswith("Every"))
        self.assertTrue(solve_linear("x=x+1").startswith("No solution"))

    def test_reject_expressions(self):
        for expr in ("1/0=x","x*x=9","4/x=1","1=x**2","x=abc()","x=y","x=2[0]","x=1=2"):
            with self.assertRaises(ValueError):
                solve_linear(expr)
        for expr in ("1/0", "1.0.real", "100**2000", "abc()", "sqrt(-2)"):
            with self.assertRaises(ValueError):
                app.calculate(expr)

    def test_direct_routes(self):
        self.assertIn("x = 5",self.ask("/solve 3(x-2)=9"))
        self.assertIn("x = 5",self.ask("Solve 2x = 10"))
        self.assertIn("= 11.25", self.ask("What is 15% of 75?"))
        self.assertIn("= 0.3", self.ask("/calc 0.1 + 0.2"))
        self.assertIn("Sum = 3.3", self.ask("/stats Amount", [TABLE]))

    def test_full_table(self):
        source={"title":"sample.tsv","text":"Index\tNet sales\n"+"A\t0.01\n"*12000+"B\t-4.23\n"}
        self.assertIn("Sum = 115.77",self.ask("/stats 2 Net sales",[TABLE,source]))
        result=column_stats([TABLE],1,"amount")
        for phrase in ("Mean = 1.65","Minimum = 1.2","Maximum = 2.1","Blank cells = 1"):
            self.assertIn(phrase,result)

    def test_bad_column(self):
        for data in ("a,a\n1,2", "a,b\n1\n","a\nNaN","a\ninf","a\n1,000","a\n#VALUE!"):
            with self.assertRaises(ValueError):
                column_stats([{"title":"t.csv","text":data}],1,"a")

    def test_checks(self):
        fence = chr(96)*3
        self.assertIn("Python block",check_answer(fence+"python\ndef missing(:\n"+fence,0)[0])
        self.assertFalse(check_answer(fence+"python\nraise Exception('never executed')\n"+fence,0))
        self.assertTrue(check_answer("5*6 = 31",0))
        self.assertFalse(check_answer("5*6 = 30",0))
        self.assertTrue(check_answer("See [4]",2))
        self.assertTrue(check_answer("Claim",1,True))
        self.assertFalse(check_answer("Supported [1]",1,True))

    def test_task_profiles(self):
        self.assertEqual(classify("Debug this Python function"),"code")
        self.assertEqual(classify("How many people are there?"),"math")
        self.assertEqual(classify("Compare these plans"),"analysis")
        self.assertLess(options("code",False,app.MODEL,8192)["temperature"],
                        options("general",False,app.MODEL,8192)["temperature"])

    def test_large_follow_up(self):
        msg=app.build_messages([("Aster launch","abc "*7000+"Aster launched in March.")],
                               "When was Aster launched?",[],"Aster launched")
        self.assertIn("March",msg[-2]["content"])

    def test_fast_and_deep(self):
        for word, flag, large in (("Normal question",False,False),("/deep help",False,True),
                                  ("/fast help",True,False),("How many seats on 2 buses with 4 seats?",False,False)):
            with patch.object(app,"generate",return_value=("reply",[],False)) as gen:
                self.ask(word,deep=flag)
                self.assertEqual(gen.call_count,1)
                self.assertEqual(gen.call_args.kwargs["model"],app.DEEP_MODEL if large else app.MODEL)
                self.assertEqual(gen.call_args.kwargs["thinking"],large)

    def test_check_does_not_escalate(self):
        with patch.object(app,"generate",side_effect=[("draft",[],False),("better",[],False)]) as gen:
            self.assertEqual(self.ask("/check Compose a plan"),"better")
            self.assertTrue(all(c.kwargs["model"] == app.MODEL for c in gen.call_args_list))
            self.assertNotIn(("token","draft"),self.events)

    def test_one_repair(self):
        with patch.object(app,"generate",side_effect=[("3 + 2 = 7",[],False),("3 + 2 = 5",[],False)]) as gen:
            self.assertEqual(self.ask("Add three to two"),"3 + 2 = 5")
            self.assertEqual(gen.call_count,2)
            self.assertIn(("replace","3 + 2 = 5"),self.events)

    def test_bad_repair_warns(self):
        with patch.object(app,"generate",side_effect=[("See [2]",[],False),("See [4]",[],False)]) as gen:
            self.assertEqual(self.ask("What happened?",[TABLE]),"See [2]")
            self.assertEqual(gen.call_count,2)
            self.assertTrue(any(e=="warning" and "Invalid source" in t for e,t in self.events))

    def test_two_tools(self):
        one={"function":{"name":"column_stats","arguments":{"source":1,"column":"Amount"}}}
        two={"function":{"name":"calculate","arguments":{"expression":"3.3/2"}}}
        with patch.object(app,"generate",side_effect=[("",[one],False),("",[two],False),("1.65 [1]",[],False)]) as gen:
            self.assertEqual(self.ask("Compute the mean",[TABLE]),"1.65 [1]")
            self.assertEqual(gen.call_count,3)
            self.assertEqual(len([e for e,t in self.events if e=="math"]),2)

    def test_loop_limit(self):
        call={"function":{"name":"calculate","arguments":{"expression":"6*7"}}}
        with patch.object(app,"generate",side_effect=[("",[call],False)]*2+[("42",[],False)]) as gen:
            self.ask("Calculate the product.")
            self.assertEqual(gen.call_args.kwargs["tools"],[])
        with self.assertRaises(ValueError):
            with patch.object(app,"generate",return_value=("",[{"function":{"name":"unsupported"}}],False)):
                self.ask("Calculate the product.")

    def test_stream(self):
        events=[{"message":{"thinking":"private"}},{"message":{"content":"42"}},{"done":True}]
        data=io.BytesIO(b"\n".join(json.dumps(e).encode() for e in events))
        with patch.object(app,"local_request",return_value=data) as local:
            self.assertEqual(self.ask("Answer in digits."),"42")
            self.assertEqual(local.call_args.args[1]["keep_alive"],"90s")
            self.assertEqual([s for k,s in self.events if k=="token"],["42"])

    def test_failed_review(self):
        with patch.object(app,"generate",side_effect=[("draft",[],False),RuntimeError("failed")]):
            self.assertEqual(self.ask("/review Give a summary"),"draft")

    def test_timeout_fallback(self):
        with patch.object(app,"generate",side_effect=[("",[],True),("recovered",[],False)]) as gen:
            self.assertEqual(self.ask("/deep Reason about an idea"),"recovered")
            self.assertFalse(gen.call_args.kwargs.get("thinking",False))


if __name__ == "__main__":
    def block_calls(event, args):
        if event.startswith(("socket.", "subprocess.", "os.system", "os.startfile")):
            raise AssertionError("No external calls allowed")
    sys.addaudithook(block_calls)
    unittest.main()
