"""Unit, integration and UI regression tests. No network or API key required."""
import json, tempfile, os, unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from scheduleflow.domain import DEFAULT_TEXT,roster,default_rules,InputError,validate_staff,validate_rules
from scheduleflow.language import interpret,apply_extraction,extract_gemini,Clarification
from scheduleflow.optimizer import solve,audit
from scheduleflow.storage import Archive
from scheduleflow.benchmark import LANGUAGE_CASES

class LanguageTests(unittest.TestCase):
    def test_labeled_cases(self):
        for name,text,expected in LANGUAGE_CASES:
            with self.subTest(case=name):
                if expected is None:
                    with self.assertRaises(InputError): interpret(text)
                else: self.assertEqual(interpret(text)['rules'],expected)
    def test_schema_rejects_unknown_kind(self):
        with self.assertRaises(InputError): apply_extraction({'updates':[{'kind':'run_shell','value':1}],'questions':[]})
    def test_schema_rejects_types_and_bounds(self):
        for val in [True,'3',3.5,-1,101]:
            with self.subTest(val=val),self.assertRaises(InputError): apply_extraction({'updates':[{'kind':'demand','value':val,'shift':'morning','days':[1]}],'questions':[]})
    def test_schema_rejects_extra_fields(self):
        with self.assertRaises(InputError): apply_extraction({'updates':[{'kind':'fairness','value':4,'override_validation':True}],'questions':[]})
    def test_schema_rejects_duplicate_days(self):
        with self.assertRaises(InputError): apply_extraction({'updates':[{'kind':'demand','value':3,'shift':'morning','days':[1,1]}],'questions':[]})
    def test_schema_rejects_conflicts(self):
        with self.assertRaises(Clarification): apply_extraction({'updates':[{'kind':'cap','value':1,'weeks':[1,2]},{'kind':'cap','value':3,'weeks':[1]}],'questions':[]})
    def test_schema_rejects_partial_ambiguity(self):
        with self.assertRaises(Clarification): apply_extraction({'updates':[{'kind':'fairness','value':4}],'questions':['Which days?']})
    def test_mock_gemini_success(self):
        payload={'updates':[dict(kind='demand',shift='evening',days=[6,7,13,14],value=3)],'questions':[]}
        def transport(body,key,model,timeout):
            self.assertEqual(key,'test-key'); self.assertEqual(timeout,30); self.assertIn('responseJsonSchema',body['generationConfig']); self.assertEqual(body['contents'][0]['parts'][0]['text'],'Three staff on weekends for evenings')
            return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(payload)}]}}]}
        result=interpret('Three staff on weekends for evenings','gemini','test-key',transport=transport)
        self.assertEqual(result['rules']['demand'][5]['evening'],3); self.assertEqual(result['source'],'gemini')
    def test_mock_gemini_bad_schema(self):
        def transport(*_): return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'{"updates": [{"kind":"cap","value":99,"weeks":[1]}],"questions":[]}'}]}}]}
        with self.assertRaises(InputError): interpret('No one works 99 days','gemini','test-key',transport=transport)
    def test_mock_gemini_invalid_json(self):
        def transport(*_): return {'candidates':[{'content':{'parts':[{'text':'not JSON'}]}}]}
        with self.assertRaises(InputError): extract_gemini('Some text','test-key',transport=transport)
    def test_mock_gemini_provider_error(self):
        def transport(*_): raise InputError('Gemini was unreachable.')
        with self.assertRaises(InputError): interpret('Need 2 morning employees','gemini','test-key',transport=transport)
    def test_no_credentials_no_call(self):
        with patch.dict(os.environ,{'GEMINI_API_KEY':''}):
            with self.assertRaises(InputError): extract_gemini('Need 2 morning employees',transport=lambda *_:self.fail('Network called'))

class OptimizationTests(unittest.TestCase):
    def setUp(self): self.staff=roster(); self.rules=default_rules()
    def test_generator_reproducibility(self):
        self.assertEqual(roster(),roster()); self.assertNotEqual(roster(),roster(23)); self.assertEqual(len(self.staff),20)
    def test_independent_audit_detects_tampering(self):
        res=solve(self.staff,self.rules); rows=res['rows']; self.assertEqual(audit(self.staff,self.rules,[],rows)['violations'],0)
        self.assertGreater(audit(self.staff,self.rules,[],rows[1:])['violations'],0)
        self.assertGreater(audit(self.staff,self.rules,[],rows+[rows[0]])['violations'],0)
        self.assertGreater(audit(self.staff,self.rules,[],rows+[(999,0,'morning')])['violations'],0)
    def test_optimal_normal(self):
        res=solve(self.staff,self.rules); self.assertEqual(res['status'],'OPTIMAL'); self.assertEqual(res['metrics']['coverage'],1); self.assertEqual(res['metrics']['violations'],0); self.assertEqual(len(res['rows']),56); self.assertEqual(res['metrics']['objective'],res['bound'])
    def test_day_specific_demand(self):
        rules=interpret('Need 3 evening employees on weekends.')['rules']; res=solve(self.staff,rules)
        self.assertEqual(len(res['rows']),60); self.assertEqual(res['metrics']['violations'],0)
        self.assertEqual(sum(d==5 and s=='evening' for _,d,s in res['rows']),3)
    def test_pin(self):
        res=solve(self.staff,self.rules,[(0,0,'morning')]); self.assertIn((0,0,'morning'),res['rows'])
    def test_infeasible_skill_shortage(self):
        res=solve(roster(scenario='shortage'),self.rules); self.assertEqual(res['status'],'INFEASIBLE'); self.assertIn('only 0 available',res['conflicts'][0]); self.assertNotIn('rows',res)
    def test_infeasible_weekly_capacity(self):
        rules=default_rules(); rules['caps']=[1,1]; res=solve(self.staff,rules); self.assertEqual(res['status'],'INFEASIBLE'); self.assertTrue(any('20' in x for x in res['conflicts']))
    def test_infeasible_pin(self):
        res=solve(self.staff,self.rules,[(1,0,'morning')]); self.assertEqual(res['status'],'INFEASIBLE'); self.assertTrue(any('pinned' in x for x in res['conflicts']))
    def test_pin_double_shift(self):
        res=solve(self.staff,self.rules,[(0,0,'morning'),(0,0,'evening')]); self.assertEqual(res['status'],'INFEASIBLE')
    def test_greedy_partial_never_claims_feasible(self):
        res=solve(roster(scenario='shortage'),self.rules,method='greedy'); self.assertEqual(res['status'],'PARTIAL'); self.assertLess(res['metrics']['coverage'],1)
    def test_timeout_unknown(self):
        res=solve(self.staff,self.rules,seconds=0); self.assertEqual(res['status'],'UNKNOWN'); self.assertNotIn('rows',res)
    def test_zero_demand(self):
        rules=default_rules(); rules['demand']=[{'morning':0,'evening':0} for _ in range(14)]; res=solve(self.staff,rules); self.assertEqual(res['rows'],[]); self.assertEqual(res['metrics']['coverage'],1); self.assertIsNone(res['metrics']['preference_rate'])
    def test_invalid_inputs(self):
        with self.assertRaises(InputError): solve(self.staff,self.rules,[(99,0,'morning')])
        with self.assertRaises(InputError): solve(self.staff,self.rules,seconds=-1)
        with self.assertRaises(InputError): validate_staff([])
        with self.assertRaises(InputError): validate_rules({'demand':[]})
    def test_fairness_tradeoff(self):
        people=roster(42,'cross-trained'); a=default_rules(); b=default_rules(); a['fairness']=0; b['fairness']=12
        low=solve(people,a); high=solve(people,b); self.assertLessEqual(high['metrics']['workload_range'],low['metrics']['workload_range'])

class IntegrationTests(unittest.TestCase):
    def test_archive_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Archive(Path(tmp)/'run.sqlite'); record=a.save({'original':'Need 2 morning staff','result':{'status':'OPTIMAL'}})
            self.assertEqual(a.get(record['id']),record); self.assertEqual(len(a.list()),1)
    def test_ui_revision_and_archival(self):
        script=Path(__file__).with_name('app.py').resolve()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'SCHEDULEFLOW_DB':str(Path(tmp)/'runs.sqlite')}):
            app=AppTest.from_file(str(script),default_timeout=30).run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label=='Interpret requirements').click().run()
            self.assertFalse(app.exception)
            next(c for c in app.checkbox if 'reviewed' in c.label).check().run()
            next(b for b in app.button if b.label=='Generate verified schedule').click().run()
            self.assertFalse(app.exception)
            first=app.session_state['last']; self.assertEqual(len(first['result']['rows']),56)
            app.text_area[0].set_value('Need 3 evening employees on weekends.').run()
            next(b for b in app.button if b.label=='Interpret requirements').click().run(); next(c for c in app.checkbox if 'reviewed' in c.label).check().run()
            next(b for b in app.button if b.label=='Generate verified schedule').click().run()
            self.assertFalse(app.exception); second=app.session_state['last']; self.assertEqual(second['parent'],first['id']); self.assertEqual(len(second['result']['rows']),60)
            self.assertEqual(len(Archive(Path(tmp)/'runs.sqlite').list()),2)
    def test_ui_clarification_blocks_solve(self):
        script=Path(__file__).with_name('app.py').resolve()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'SCHEDULEFLOW_DB':str(Path(tmp)/'runs.sqlite')}):
            app=AppTest.from_file(str(script),default_timeout=30).run(); app.text_area[0].set_value('A few workers please').run(); next(b for b in app.button if b.label=='Interpret requirements').click().run()
            self.assertFalse(app.exception); self.assertTrue(app.session_state['issue']); self.assertFalse(any(b.label=='Generate verified schedule' for b in app.button))
