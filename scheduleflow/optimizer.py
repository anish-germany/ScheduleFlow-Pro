"""CP-SAT optimization, greedy comparator, and independent verification."""
from collections import Counter
from math import isfinite
import time
from ortools.sat.python import cp_model
from .domain import SHIFTS,DAYS,InputError,eligible,validate_rules,validate_staff,validate_pins


def audit(staff,rules,pins,rows):
    errors=[]; slots=Counter(); daily=Counter(); weekly=Counter(); loads=Counter(); accepted=set(); preferred=0; expressed=0
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=3:
            errors.append('Malformed assignment'); continue
        i,d,s=row
        if type(i) is not int or type(d) is not int or not 0<=i<len(staff) or not 0<=d<DAYS or s not in SHIFTS:
            errors.append('Unknown employee, day or shift'); continue
        if (i,d,s) in accepted:
            errors.append(f'Duplicate assignment: {staff[i]["name"]} day {d+1} {s}'); continue
        accepted.add((i,d,s)); slots[d,s]+=1; daily[i,d]+=1; weekly[i,d//7]+=1; loads[i]+=1
        if not eligible(staff[i],d,s): errors.append(f'{staff[i]["name"]} ineligible for day {d+1} {s}')
        if staff[i]['prefer']!='none': expressed+=1; preferred+=staff[i]['prefer']==s
    for d in range(DAYS):
        for s in SHIFTS:
            expected=rules['demand'][d][s]
            if slots[d,s]!=expected: errors.extend([f'Day {d+1} {s}: {slots[d,s]}/{expected}']*abs(slots[d,s]-expected))
    for (i,d),n in daily.items(): errors.extend([f'{staff[i]["name"]} multiple shifts day {d+1}']*max(0,n-1))
    for (i,w),n in weekly.items(): errors.extend([f'{staff[i]["name"]} exceeds week {w+1} cap']*max(0,n-rules['caps'][w]))
    for i,d,s in set(map(tuple,pins))-accepted: errors.append(f'Missing pin: {staff[i]["name"]} day {d+1} {s}')
    required=sum(sum(x.values()) for x in rules['demand']); filled=sum(min(slots[d,s],rules['demand'][d][s]) for d in range(DAYS) for s in SHIFTS)
    workloads=[loads[i] for i in range(len(staff))]; spread=max(workloads)-min(workloads)
    return {'violations':len(errors),'coverage':filled/required if required else 1.0,'filled':filled,'required':required,
            'workload_range':spread,'preference_rate':preferred/expressed if expressed else None,'preferred':preferred,'expressed':expressed,
            'objective':rules['fairness']*spread+rules['preference']*(expressed-preferred),'workloads':workloads,'errors':errors}


def diagnostics(staff,rules,pins):
    messages=[]; slot_pins=Counter((d,s) for i,d,s in pins); employee_days=Counter((i,d) for i,d,s in pins); pin_weeks=Counter((i,d//7) for i,d,s in pins)
    for d in range(DAYS):
        for s in SHIFTS:
            need=rules['demand'][d][s]; pool=sum(eligible(p,d,s) for p in staff)
            if pool<need: messages.append(f'Day {d+1} {s}: needs {need}, only {pool} available and qualified. Reduce demand or add qualified availability.')
            if slot_pins[d,s]>need: messages.append(f'Day {d+1} {s}: {slot_pins[d,s]} fixed assignments exceed demand {need}. Remove pins or change demand.')
        total=sum(rules['demand'][d].values()); pool=sum(any(eligible(p,d,s) for s in SHIFTS) for p in staff)
        if total>pool: messages.append(f'Day {d+1}: {total} positions exceed {pool} distinct available employees.')
    for w,cap in enumerate(rules['caps']):
        days=range(w*7,w*7+7); need=sum(sum(rules['demand'][d].values()) for d in days)
        capacity=sum(min(cap,sum(any(eligible(p,d,s) for s in SHIFTS) for d in days)) for p in staff)
        if need>capacity: messages.append(f'Week {w+1}: needs {need} assignments; availability and the {cap}-day cap allow at most {capacity}. Raise the cap or reduce demand.')
        for s in SHIFTS:
            needed=sum(rules['demand'][d][s] for d in days); able=sum(min(cap,sum(eligible(p,d,s) for d in days)) for p in staff)
            if needed>able: messages.append(f'Week {w+1} {s}: needs {needed} assignments; qualified weekly capacity is at most {able}.')
    for i,d,s in pins:
        if not eligible(staff[i],d,s): messages.append(f'{staff[i]["name"]} cannot cover pinned day {d+1} {s}: check availability and qualification.')
    for (i,d),n in employee_days.items():
        if n>1: messages.append(f'{staff[i]["name"]} is pinned to multiple shifts on day {d+1}.')
    for (i,w),n in pin_weeks.items():
        if n>rules['caps'][w]: messages.append(f'{staff[i]["name"]} has too many pins in week {w+1}.')
    return messages


def solve(staff,rules,pins=(),method='cp-sat',seconds=5):
    staff=validate_staff(staff); rules=validate_rules(rules); pins=validate_pins(pins,staff)
    if method not in ('cp-sat','greedy'): raise InputError('Unknown planning method.')
    if type(seconds) not in (int,float) or not isfinite(seconds) or not 0<=seconds<=60: raise InputError('Solver time must be between 0 and 60 seconds.')
    start=time.monotonic()
    if method=='greedy':
        rows=[]; loads=Counter(); slots=Counter(); daily=set(); weekly=Counter()
        def add(i,d,s):
            if not eligible(staff[i],d,s) or (i,d) in daily or weekly[i,d//7]>=rules['caps'][d//7] or slots[d,s]>=rules['demand'][d][s]: return False
            rows.append((i,d,s)); daily.add((i,d)); weekly[i,d//7]+=1; slots[d,s]+=1; loads[i]+=1; return True
        for i,d,s in pins: add(i,d,s)
        for d in range(DAYS):
            for s in sorted(SHIFTS,key=lambda x:sum(eligible(p,d,x) for p in staff)):
                for i in sorted(range(len(staff)),key=lambda i:(loads[i],staff[i]['prefer'] not in (s,'none'),i)):
                    if slots[d,s]>=rules['demand'][d][s]: break
                    add(i,d,s)
        metrics=audit(staff,rules,pins,rows)
        return {'status':'PARTIAL' if metrics['violations'] else 'FEASIBLE','rows':sorted(rows),'metrics':metrics,'seconds':time.monotonic()-start}
    model=cp_model.CpModel(); x={(i,d,s):model.new_bool_var(f'x{i}_{d}_{s}') for i in range(len(staff)) for d in range(DAYS) for s in SHIFTS}; reasons={}
    def guard(label):
        v=model.new_bool_var(label); model.add_assumption(v); reasons[v.index]=label; return v
    for d in range(DAYS):
        for s in SHIFTS:
            need=rules['demand'][d][s]
            model.add(sum(x[i,d,s] for i in range(len(staff)))==need).only_enforce_if(guard(f'Day {d+1} {s} coverage = {need}'))
    loads=[]
    for i,p in enumerate(staff):
        for d in range(DAYS):
            model.add_at_most_one(x[i,d,s] for s in SHIFTS)
            for s in SHIFTS:
                if not eligible(p,d,s): model.add(x[i,d,s]==0)
        for w,cap in enumerate(rules['caps']):
            model.add(sum(x[i,d,s] for d in range(w*7,w*7+7) for s in SHIFTS)<=cap).only_enforce_if(guard(f'{p["name"]} week {w+1} cap = {cap}'))
        load=model.new_int_var(0,DAYS,f'load{i}'); model.add(load==sum(x[i,d,s] for d in range(DAYS) for s in SHIFTS)); loads.append(load)
    for i,d,s in pins: model.add(x[i,d,s]==1).only_enforce_if(guard(f'Pin {staff[i]["name"]}, day {d+1} {s}'))
    hi=model.new_int_var(0,DAYS,'largest_load'); lo=model.new_int_var(0,DAYS,'smallest_load')
    model.add_max_equality(hi,loads); model.add_min_equality(lo,loads)
    model.minimize(rules['fairness']*(hi-lo)+rules['preference']*sum(v for (i,d,s),v in x.items() if staff[i]['prefer'] not in ('none',s)))
    solver=cp_model.CpSolver(); solver.parameters.max_time_in_seconds=seconds; solver.parameters.num_search_workers=1; solver.parameters.random_seed=42
    status=solver.solve(model); result={'status':solver.status_name(status),'seconds':time.monotonic()-start}
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        rows=[k for k,v in x.items() if solver.value(v)]; metrics=audit(staff,rules,pins,rows)
        if metrics['violations'] or abs(metrics['objective']-solver.objective_value)>1e-6:
            raise RuntimeError('Independent schedule audit rejected the solver output.')
        result.update(rows=rows,metrics=metrics,bound=solver.best_objective_bound)
    elif status==cp_model.INFEASIBLE:
        core=[reasons[k] for k in solver.sufficient_assumptions_for_infeasibility() if k in reasons]
        result.update(conflicts=diagnostics(staff,rules,pins) or ['The solver proved these rules cannot all hold together. Review the conflict set.'],conflict_core=core)
    elif status==cp_model.UNKNOWN: result['message']='Search ended without a verified solution or infeasibility proof. Increase the search budget or simplify the input.'
    else: result['message']='The solver rejected its model; report this error before using a schedule.'
    return result
