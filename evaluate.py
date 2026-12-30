"""Reproducible evaluation. Live Gemini benchmarking is explicit and optional."""
import argparse,csv,json,os,statistics,time
from pathlib import Path
from scheduleflow.domain import roster,default_rules,InputError,DEFAULT_TEXT
from scheduleflow.language import interpret
from scheduleflow.optimizer import solve
from scheduleflow.benchmark import LANGUAGE_CASES

ROOT=Path(__file__).parent/'docs'
FIELDS=['seed','scenario','expected','method','status','seconds','violations','coverage','filled','required','workload_range','preference_rate','objective','bound']

def write(path,rows,fields):
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n'); writer.writeheader(); writer.writerows(rows)

def cases(seed):
    for scenario in ['normal','weekend-demand','cross-trained','shortage','weekly-conflict','pin-conflict']:
        people=roster(seed,scenario); rules=default_rules(); pins=[]; expected='feasible'
        if scenario=='weekend-demand':
            for d in (5,6,12,13): rules['demand'][d]['evening']=3
        elif scenario=='shortage': expected='infeasible'
        elif scenario=='weekly-conflict': rules['caps']=[1,1]; expected='infeasible'
        elif scenario=='pin-conflict': pins=[(1,0,'morning')]; expected='infeasible'
        yield people,rules,pins,scenario,expected

def language_eval(mode='offline',model='gemini-2.5-flash'):
    rows=[]
    for case,text,wanted in LANGUAGE_CASES:
        start=time.monotonic(); actual=None; error=''
        try: actual=interpret(text,mode,model=model)['rules']; outcome='parsed'
        except InputError as e:
            error=str(e); outcome='clarification_or_rejection'
            if mode=='gemini' and any(x in error for x in ('Gemini request failed','Gemini was unreachable','Provide a Gemini API key','Gemini did not finish','Gemini response could not')): outcome='provider_error'
        passed=outcome!='provider_error' and ((actual==wanted) if wanted is not None else actual is None)
        rows.append(dict(case=case,instruction=text,expected='parse' if wanted is not None else 'clarify/reject',outcome=outcome,passed=int(passed),seconds=round(time.monotonic()-start,4),error=error))
    return rows

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--gemini',action='store_true',help='Make paid/quota-limited live API calls using GEMINI_API_KEY'); args=parser.parse_args()
    if args.gemini:
        if not os.getenv('GEMINI_API_KEY'): parser.error('Set GEMINI_API_KEY before running live Gemini evaluation.')
        rows=language_eval('gemini',os.getenv('GEMINI_MODEL','gemini-2.5-flash')); write(ROOT/'gemini_language_results.csv',rows,list(rows[0])); print('Gemini exact outcomes:',sum(r['passed'] for r in rows),'/',len(rows)); return
    records=[]; fairness=[]
    for seed in [11,23,42,73,109]:
        for staff,rules,pins,scenario,wanted in cases(seed):
            for method in ('greedy','cp-sat'):
                res=solve(staff,rules,pins,method=method,seconds=3)
                records.append(dict(seed=seed,scenario=scenario,expected=wanted,method=method,status=res['status'],seconds=round(res['seconds'],4),bound=res.get('bound'),**res.get('metrics',{})))
        for weight in [0,1,4,8,12]:
            rules=default_rules(); rules['fairness']=weight; res=solve(roster(seed,'cross-trained'),rules,seconds=3)
            fairness.append(dict(seed=seed,fairness_weight=weight,preference_weight=rules['preference'],status=res['status'],seconds=round(res['seconds'],4),**res.get('metrics',{})))
    write(ROOT/'results.csv',records,FIELDS)
    write(ROOT/'fairness_sensitivity.csv',fairness,['seed','fairness_weight','preference_weight','status','seconds','violations','coverage','workload_range','preference_rate','objective'])
    language=language_eval(); write(ROOT/'language_results.csv',language,list(language[0]))
    cp=[r for r in records if r['method']=='cp-sat']; valid=[r for r in cp if r['status'] in ('OPTIMAL','FEASIBLE')]; negatives=[r for r in cp if r['expected']=='infeasible']; positives=[r for r in cp if r['expected']=='feasible']
    pairs=[]
    for a,b in zip(records[::2],records[1::2]):
        if a['status']=='FEASIBLE' and b['status'] in ('OPTIMAL','FEASIBLE'): pairs.append((a,b))
    summary=dict(planner_runs=len(records),scenarios=len(cp),cp_valid=len(valid),cp_optimal=sum(r['status']=='OPTIMAL' for r in cp),cp_feasible_expected=len(positives),cp_infeasible_expected=len(negatives),cp_infeasible_correct=sum(r['status']=='INFEASIBLE' for r in negatives),hard_violations=sum(r['violations'] for r in valid),min_coverage=min((r['coverage'] for r in valid),default=None),paired_feasible=len(pairs),greedy_mean_objective=statistics.mean(a['objective'] for a,b in pairs),cp_mean_objective=statistics.mean(b['objective'] for a,b in pairs),cp_mean_seconds=statistics.mean(r['seconds'] for r in cp),language_cases=len(language),language_passed=sum(r['passed'] for r in language),fairness_runs=len(fairness),gemini='not run without credentials')
    (ROOT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))
    assert summary['hard_violations']==0 and summary['cp_infeasible_correct']==len(negatives) and len(valid)==len(positives), 'Unexpected solver status'
    assert summary['language_passed']==len(language), 'Offline benchmark failed'
if __name__=='__main__': main()
