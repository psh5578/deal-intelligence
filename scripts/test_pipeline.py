import unittest
from run import ROOT, read_json, research, deal, pe, write, check, byid
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.cases=read_json(ROOT/'inputs/deals.json')['cases']; self.r=research(self.cases); self.a=deal(self.r); self.p=pe(self.r); self.w=write(self.r,self.a,self.p); self.q=check(self.cases,self.r,self.a,self.p,self.w)
    def test_equity(self): self.assertEqual(byid(self.a)['DI-001']['implied_equity_eok'],1200)
    def test_conflict(self):
        self.assertIsNone(byid(self.r)['DI-003']['facts']['consideration_eok']); self.assertIsNone(byid(self.a)['DI-003']['implied_equity_eok']); self.assertEqual(byid(self.q)['DI-003']['verdict'],'HOLD')
    def test_conflict_summary_requires_hold(self):
        self.w[2]['summary'] = '거래 대가가 상충한다.'
        review = byid(check(self.cases,self.r,self.a,self.p,self.w))['DI-003']
        self.assertIn('보류 문구 누락', review['issues'])
        self.assertIn('보류', write(self.r,self.a,self.p)[2]['summary'])

    def test_missing(self):
        self.assertIsNone(byid(self.p)['DI-004']['fund']); self.assertIsNone(byid(self.a)['DI-004']['implied_equity_eok'])
    def test_stage(self):
        self.assertEqual(byid(self.a)['DI-001']['stage'],'SPA 체결'); self.assertIsNone(byid(self.r)['DI-001']['facts']['closed_on']); self.assertEqual(byid(self.a)['DI-002']['stage'],'종결')
    def test_bad_source(self):
        self.w[0]['sources']=['fake']; self.assertEqual(check(self.cases,self.r,self.a,self.p,self.w)[0]['verdict'],'HOLD')
    def test_counts(self): self.assertEqual([x['verdict'] for x in self.q].count('REVIEW'),3)
    def test_tampered_value(self):
        self.a[0]['implied_equity_eok']=999; self.assertEqual(check(self.cases,self.r,self.a,self.p,self.w)[0]['verdict'],'HOLD')
if __name__=='__main__': unittest.main()
