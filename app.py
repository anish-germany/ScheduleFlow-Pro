"""ScheduleFlow Pro — manager-facing Streamlit application."""
from datetime import date, timedelta
from pathlib import Path
import json, os, sqlite3
import pandas as pd
import streamlit as st
from scheduleflow.domain import DEFAULT_TEXT, SHIFTS, DAYS, InputError, roster, labels, validate_staff, fingerprint
from scheduleflow.language import interpret, Clarification
from scheduleflow.optimizer import solve
from scheduleflow.storage import Archive

st.set_page_config(page_title='ScheduleFlow | Workforce planner',page_icon='📅',layout='wide')
st.markdown('''<style>
.block-container{max-width:1360px;padding-top:2rem;padding-bottom:3rem}
[data-testid="stMetric"]{background:#fff;border:1px solid #dfe7ed;border-radius:12px;padding:14px 18px;min-height:110px}
[data-testid="stSidebar"]{border-right:1px solid #dfe7ed}
[data-testid="stHeading"] h1{letter-spacing:-.045em}
</style>''',unsafe_allow_html=True)
state=st.session_state
archive=Archive()
with st.sidebar:
    st.markdown('### ScheduleFlow')
    st.caption('Workforce decision support')
    st.divider()
    st.subheader('Workspace')
    scenario=st.selectbox('Roster scenario',['normal','cross-trained','shortage','weekly conflict'],format_func=lambda x:x.replace('-',' ').title())
    seed=st.number_input('Roster seed',min_value=0,max_value=100000,value=42,step=1)
    monday=date.today()-timedelta(days=date.today().weekday())
    start=st.date_input('Week 1 starts (Monday)',value=monday)
    if start.weekday()!=0: st.error('Select a Monday to align the planning weeks.')
    seconds=st.slider('CP-SAT search limit (seconds)',1,30,5)
    st.divider()
    st.subheader('Language engine')
    mode=st.radio('Extraction mode',['offline','gemini'],format_func=lambda v:'Offline rules' if v=='offline' else 'Gemini AI')
    key=None; model=os.getenv('GEMINI_MODEL','gemini-2.5-flash')
    if mode=='gemini':
        key=st.text_input('Gemini API key (optional if environment set)',type='password')
        model=st.text_input('Gemini model ID',value=model)
        st.caption('Only your instruction text is sent to Google. Do not include personal or confidential data. API calls may incur charges.')
    else: st.caption('No API, no credential, no network request.')
    st.divider()
    st.caption('Local single-manager workspace · synthetic roster · no login')

revision=(int(seed),scenario)
if state.get('workspace_revision')!=revision:
    state.workspace_revision=revision
    state.draft=None; state.last=None; state.previous=None; state.issue=None
sid=f'{seed}-{scenario}'
st.title('Workforce planner')
st.caption(f'{start:%d %b} – {start+timedelta(days=13):%d %b %Y}  ·  Two-week planning window  ·  20 synthetic employees')
planning,team,results,history,lab=st.tabs(['Plan requirements','Employee roster','Schedule & insights','Run history','Evaluation'])
base=roster(int(seed),scenario)
day_labels=labels(); date_labels=labels(start)
with team:
    st.subheader('Employee roster')
    st.caption('Availability is a day-level hard constraint. A qualification permits that shift; preferences are optional soft rules.')
    edited=st.data_editor(pd.DataFrame([{'Employee':p['name'],'Qualified shifts':p['skills'],'Available days':[day_labels[d] for d in p['available']],'Preferred shift':p['prefer']} for p in base]),key='roster-'+sid,hide_index=True,num_rows='fixed',column_config={
        'Employee':st.column_config.TextColumn(required=True,width='medium'),
        'Qualified shifts':st.column_config.MultiselectColumn(options=list(SHIFTS),width='medium'),
        'Available days':st.column_config.MultiselectColumn(options=day_labels,width='large'),
        'Preferred shift':st.column_config.SelectboxColumn(options=[*SHIFTS,'none'],required=True,width='medium')})
    staff=None
    try:
        staff=validate_staff([dict(name=r['Employee'],skills=list(r['Qualified shifts'] or []),available=[day_labels.index(d) for d in (r['Available days'] or [])],prefer=r['Preferred shift']) for r in edited.to_dict('records')])
    except (InputError,ValueError,TypeError) as err: st.error(f'Roster needs correction: {err}')
    if staff:
        col=st.columns(3)
        col[0].metric('Employees',len(staff)); col[1].metric('Morning qualified',sum('morning' in p['skills'] for p in staff)); col[2].metric('Evening qualified',sum('evening' in p['skills'] for p in staff))
        st.download_button('Export roster JSON',json.dumps(staff,indent=2),file_name='roster.json',mime='application/json')
with planning:
    st.subheader('1. Describe staffing needs')
    initial=DEFAULT_TEXT.replace('five','one') if scenario=='weekly conflict' else DEFAULT_TEXT
    raw=st.text_area('Manager instructions',value=initial,key='instructions-'+sid,height=170,max_chars=4000)
    with st.expander('Examples and interpretation rules'):
        st.code('Need 3 evening employees on weekends.\nNeed 2 qualified people on the morning shift in week 1.\nAt most 4 days in week 2.\nPrioritize balanced workloads.\nPreference weight 2.',language=None)
        st.write('Unspecified staffing defaults to two employees per shift each day; weekly caps default to five, fairness weight to four and preference weight to one. Explicit updates override defaults. Conflicting explicit updates require clarification. Individual availability, qualifications and preferences are edited in Employee roster.')
    stamp=fingerprint(raw,mode,model if mode=='gemini' else None)
    if st.button('Interpret requirements',type='primary'):
        state.draft=None; state.issue=None
        try:
            with st.spinner('Extracting and validating constraints…'):
                state.draft=dict(interpret(raw,mode,key,model),stamp=stamp,original=raw)
        except (InputError,Clarification) as err: state.issue=getattr(err,'questions',[str(err)])
    if state.get('issue'):
        st.warning('Clarification required')
        for question in state.issue: st.write('• '+question)
    draft=state.get('draft'); current=draft is not None and draft['stamp']==stamp
    if draft and not current: st.warning('Instructions or engine changed. Interpret the new input before planning.')
    if current:
        rules=draft['rules']; st.subheader('2. Review validated requirements')
        stats=st.columns(4)
        stats[0].metric('Required positions',sum(sum(d.values()) for d in rules['demand'])); stats[1].metric('Weekly limits',f"{rules['caps'][0]} / {rules['caps'][1]}"); stats[2].metric('Fairness weight',rules['fairness']); stats[3].metric('Preference weight',rules['preference'])
        st.dataframe(pd.DataFrame([{'Day':day_labels[d],'Date':date_labels[d],**rules['demand'][d]} for d in range(DAYS)]),hide_index=True,width='stretch')
        with st.expander('Structured extraction and validated JSON'):
            st.json({'source':draft['source'],'model':draft['model'],'extraction':draft['extraction'],'validated_rules':rules},expanded=False)
        st.caption('Hard: exact staffing, qualifications, availability, 1 shift/day, weekly caps and fixed assignments. Soft: workload spread and preferred shifts.')
    else: rules=None
    st.subheader('3. Fix assignments (optional)')
    pins=[]; pin_valid=True
    if staff:
        names=[p['name'] for p in staff]
        pin_grid=st.data_editor(pd.DataFrame([dict(Day=day_labels[d],Morning=[],Evening=[]) for d in range(DAYS)]),key='pins-'+sid+'-'+fingerprint(names)[:10],hide_index=True,disabled=['Day'],column_config={s.capitalize():st.column_config.MultiselectColumn(options=names) for s in SHIFTS})
        try: pins=[(names.index(n),d,s) for d,row in enumerate(pin_grid.to_dict('records')) for s in SHIFTS for n in (row[s.capitalize()] or [])]
        except (ValueError,TypeError): pin_valid=False; st.error('Invalid fixed assignment. Review the pin table.')
    plan_stamp=fingerprint(staff,rules,pins,start.isoformat(),stamp,seconds) if current and staff and pin_valid else None
    if current and staff and pin_valid:
        approved=st.checkbox('I reviewed the extracted rules, employee availability and fixed assignments.',key='approval-'+plan_stamp)
        if st.button('Generate verified schedule',type='primary',disabled=not approved or start.weekday()!=0):
            try:
                with st.spinner('Optimizing, verifying and comparing with baseline…'):
                    result=solve(staff,rules,pins,seconds=seconds); baseline=solve(staff,rules,pins,method='greedy',seconds=seconds)
                    previous=state.get('last')
                    record=archive.save(dict(schema_version=2,seed=int(seed),scenario=scenario,start=start.isoformat(),original=raw,source=draft['source'],model=draft['model'],extraction=draft['extraction'],rules=rules,employees=staff,pins=pins,result=result,baseline=baseline,limit=seconds,parent=previous['id'] if previous else None,fingerprint=plan_stamp))
                    state.previous=previous; state.last=record
                st.success(f'Planning run saved · {result["status"]}. Open Schedule & insights.')
            except (InputError,RuntimeError,OSError, sqlite3.Error) as err: st.error(f'Planning failed: {err}')
    else: st.info('Interpret your instructions and correct the roster before generating a schedule.')

def assignment_rows(record):
    result=record['result']; people=record['employees']; dates=labels(date.fromisoformat(record['start']))
    return [{'Date':dates[d],'Day':day_labels[d],'Shift':s.title(),'Employee':people[i]['name']} for i,d,s in sorted(result.get('rows',[]),key=lambda x:(x[1],x[2],x[0]))]

def display(record):
    res=record['result']; base_result=record['baseline']; st.caption(f"Run {record['id'][:8]} · {record['source']} extraction · {res['seconds']:.3f}s · {res['status']}")
    if res['status'] in ('OPTIMAL','FEASIBLE'):
        m=res['metrics']; cols=st.columns(4)
        cols[0].metric('Coverage',f"{m['coverage']:.0%}",f"{m['filled']}/{m['required']} positions")
        cols[1].metric('Hard violations',m['violations']); cols[2].metric('Workload range',m['workload_range']); cols[3].metric('Preference match',f"{m['preference_rate']:.0%}" if m['preference_rate'] is not None else 'N/A')
        st.success('Independent audit passed. '+('The weighted objective is proven optimal.' if res['status']=='OPTIMAL' else 'A verified feasible incumbent was found; optimality was not proven.'))
        st.subheader('Two-week calendar')
        rows=assignment_rows(record); dates=labels(date.fromisoformat(record['start'])); slots={(d,s):[] for d in range(DAYS) for s in SHIFTS}
        for i,d,s in res['rows']: slots[d,s].append(record['employees'][i]['name'])
        cols=st.columns(2)
        for w,col in enumerate(cols):
            with col:
                st.markdown(f'**Week {w+1}**')
                st.dataframe(pd.DataFrame([{'Date':dates[d],'Day':day_labels[d][3:],'Morning':', '.join(slots[d,'morning']) or '—','Evening':', '.join(slots[d,'evening']) or '—'} for d in range(7*w,7*w+7)]),hide_index=True,width='stretch')
        st.download_button('Download schedule CSV',pd.DataFrame(rows,columns=['Date','Day','Shift','Employee']).to_csv(index=False),file_name='schedule.csv',mime='text/csv')
        st.subheader('Workload and preference analysis')
        workload=pd.DataFrame({'Employee':[p['name'] for p in record['employees']],'Assigned shifts':m['workloads']}).set_index('Employee')
        st.bar_chart(workload,horizontal=True,color='#176B68')
        b=base_result['metrics']
        table=pd.DataFrame([['Status',res['status'],base_result['status']],['Coverage',f"{m['coverage']:.1%}",f"{b['coverage']:.1%}"],['Hard violations',str(m['violations']),str(b['violations'])],['Workload range',str(m['workload_range']),str(b['workload_range'])],['Preference match',f"{m['preference_rate']:.1%}" if m['preference_rate'] is not None else '—',f"{b['preference_rate']:.1%}" if b['preference_rate'] is not None else '—'],['Weighted objective',str(m['objective']),str(b['objective']) if not b['violations'] else 'N/A (partial)'],['Runtime (s)',f"{res['seconds']:.4f}",f"{base_result['seconds']:.4f}"]],columns=['Metric','CP-SAT','Greedy'])
        st.dataframe(table,hide_index=True,width='stretch')
        st.caption(f"Objective = {record['rules']['fairness']} × workload range + {record['rules']['preference']} × unfulfilled expressed preferences. Solver lower bound: {res['bound']:.2f}. Preference rate excludes neutral preferences.")
    elif res['status']=='INFEASIBLE':
        st.error('No schedule satisfies all hard constraints. No roster was published.')
        for c in res['conflicts']: st.write('• '+c)
        if res.get('conflict_core'):
            with st.expander('Solver conflict set (sufficient, not necessarily minimal)'): st.write(res['conflict_core'])
        st.caption(f"Greedy filled {base_result['metrics']['filled']}/{base_result['metrics']['required']} positions but is not a publishable schedule.")
    else: st.warning(res.get('message','No verified schedule is available.'))

with results:
    record=state.get('last')
    if not record: st.info('Generate a schedule in Plan requirements to see your results.')
    else:
        if record['fingerprint']!=plan_stamp: st.warning('This result reflects the previous saved inputs. Re-run planning to verify your latest edits.')
        display(record)
        old=state.get('previous')
        if old:
            st.subheader('Revision comparison')
            st.write(f"{old['result']['status']} → {record['result']['status']}")
            a,b=old['rules'],record['rules']
            diffs=[{'Rule':f'{day_labels[d]} {s}','Before':str(a['demand'][d][s]),'After':str(b['demand'][d][s])} for d in range(DAYS) for s in SHIFTS if a['demand'][d][s]!=b['demand'][d][s]]
            diffs += [{'Rule':k,'Before':str(a[k]),'After':str(b[k])} for k in ('caps','fairness','preference') if a[k]!=b[k]]
            if diffs: st.dataframe(pd.DataFrame(diffs),hide_index=True)
            if old['employees']!=record['employees']: st.info('Employee roster changed between these runs.')
            if old['pins']!=record['pins']: st.info('Fixed assignments changed between these runs.')
            if 'rows' in old['result'] and 'rows' in record['result']:
                def comparable(x): return {(r['Date'],r['Shift'],r['Employee']) for r in assignment_rows(x)}
                before,after=comparable(old),comparable(record)
                changes=[dict(Change=k,Date=d,Shift=s,Employee=n) for k,items in [('Added',after-before),('Removed',before-after)] for d,s,n in sorted(items)]
                st.metric('Assignment changes',len(changes))
                if changes: st.dataframe(pd.DataFrame(changes),hide_index=True)
        st.download_button('Download full run audit (JSON)',json.dumps(record,indent=2),file_name=f"run-{record['id'][:8]}.json",mime='application/json')
with history:
    st.subheader('Run archive')
    try:
        entries=archive.list()
        if entries:
            selected=st.selectbox('Select saved run',entries,format_func=lambda r:f'{r[1][:19]} UTC · {r[0][:8]}')
            saved=archive.get(selected[0]); st.write(f"Status: **{saved['result']['status']}**")
            st.download_button('Download archived run',json.dumps(saved,indent=2),file_name=f"run-{selected[0][:8]}.json",mime='application/json')
            with st.expander('Original input and complete audit trail'): st.json(saved,expanded=False)
        else: st.info('Your first generated run will appear here.')
    except Exception: st.error('The local archive could not be opened. Check database permissions.')
with lab:
    st.subheader('Reproducible evaluation')
    st.caption('Offline benchmark results are generated by evaluate.py. Times depend on the machine. Gemini requires a separate credentialed evaluation.')
    path=Path(__file__).parent/'docs'/'results.csv'
    if path.exists():
        data=pd.read_csv(path); st.dataframe(data,hide_index=True,width='stretch')
        if 'scenario' in data and 'objective' in data:
            subset=data[(data['scenario']=='normal') & data['status'].isin(['OPTIMAL','FEASIBLE'])]
            if not subset.empty: st.bar_chart(subset.groupby('method')['objective'].mean(),color='#176B68')
    p=Path(__file__).parent/'docs'/'language_results.csv'
    if p.exists():
        ld=pd.read_csv(p); st.metric('Offline extraction cases passed',f"{int(ld['passed'].sum())}/{len(ld)}"); st.dataframe(ld,hide_index=True)
