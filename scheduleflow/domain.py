"""Trusted domain boundary: every input is validated before optimization."""
from copy import deepcopy
import hashlib
import json
from datetime import date, timedelta
import random

SHIFTS = ('morning', 'evening')
DAYS = 14
WEEKDAYS = ('Mon','Tue','Wed','Thu','Fri','Sat','Sun')
DEFAULT_TEXT = ('We need two qualified people on the morning shift.\n'
                'We need two qualified people on the evening shift.\n'
                'No employee should work more than five days each week.\n'
                'Prioritize balanced workloads.\nPrefer employee shift preferences.')

class InputError(ValueError):
    """Invalid or ambiguous scheduling input."""

def integer(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise InputError(f'{field} must be an integer from {low} to {high}.')
    return value

def default_rules():
    return {'demand': [{s:2 for s in SHIFTS} for _ in range(DAYS)],
            'caps':[5,5], 'fairness':4, 'preference':1}

def validate_rules(r):
    if not isinstance(r,dict) or set(r) != {'demand','caps','fairness','preference'}:
        raise InputError('Rules must contain demand, caps, fairness and preference only.')
    if not isinstance(r['demand'],list) or len(r['demand']) != DAYS:
        raise InputError('Demand must contain exactly 14 days.')
    for i, d in enumerate(r['demand'],1):
        if not isinstance(d,dict) or set(d) != set(SHIFTS):
            raise InputError(f'Day {i} must specify morning and evening coverage.')
        for s in SHIFTS: integer(d[s],0,100,f'Day {i} {s} demand')
    if not isinstance(r['caps'],list) or len(r['caps']) != 2:
        raise InputError('Two weekly caps are required.')
    for v in r['caps']: integer(v,0,7,'Weekly cap')
    for k in ('fairness','preference'): integer(r[k],0,20,k)
    return deepcopy(r)

def _unique_list(value, allowable, label):
    if not isinstance(value,list): raise InputError(f'{label} must be a list.')
    if any(type(x) not in (str,int) or x not in allowable for x in value) or len(set(value)) != len(value):
        raise InputError(f'{label} contains invalid or duplicate values.')
    return value

def validate_staff(staff):
    if not isinstance(staff,list) or not 1<=len(staff)<=100:
        raise InputError('A roster must contain 1–100 employees.')
    names=set()
    for p in staff:
        if not isinstance(p,dict) or set(p) != {'name','skills','available','prefer'}:
            raise InputError('Employee must specify name, skills, availability and preference.')
        n=p['name']
        if not isinstance(n,str) or not n.strip() or len(n)>80 or n.strip().casefold() in names:
            raise InputError('Employee names must be nonempty and unique.')
        names.add(n.strip().casefold())
        _unique_list(p['skills'],SHIFTS,f'{n} qualifications')
        _unique_list(p['available'],range(DAYS),f'{n} availability')
        if p['prefer'] not in (*SHIFTS,'none'): raise InputError(f'{n} has an invalid preference.')
    return deepcopy(staff)

def validate_pins(pins,staff):
    seen=set()
    for p in pins:
        if not isinstance(p,(tuple,list)) or len(p)!=3: raise InputError('Invalid assignment pin.')
        i,d,s=p
        integer(i,0,len(staff)-1,'Pin employee'); integer(d,0,DAYS-1,'Pin day')
        if s not in SHIFTS: raise InputError('Invalid pinned shift.')
        if (i,d,s) in seen: raise InputError('Duplicate assignment pin.')
        seen.add((i,d,s))
    return sorted(seen)

def roster(seed=42, scenario='normal'):
    rng=random.Random(seed)
    staff=[]
    for i in range(20):
        skill=SHIFTS[i%2]
        available=[d for d in range(DAYS) if (d-i//2)%7 in (0,1,2) or rng.random()<.55]
        staff.append(dict(name=f'Employee {i+1:02}',skills=[skill],available=available,prefer=rng.choice(SHIFTS)))
    # Cross-training allows meaningful preference and staffing trade-offs.
    for i,p in enumerate(staff):
        if i % (2 if scenario=='cross-trained' else 5)==0: p['skills']=list(SHIFTS)
        if i%7==0: p['prefer']='none'
    if scenario=='shortage':
        for p in staff:
            if 'evening' in p['skills']: p['available']=[d for d in p['available'] if d!=0]
    return validate_staff(staff)

def eligible(p,d,s): return s in p['skills'] and d in p['available']
def labels(start=None):
    if start is None: return [f'W{d//7+1} {WEEKDAYS[d%7]}' for d in range(DAYS)]
    return [(start+timedelta(days=d)).isoformat() for d in range(DAYS)]
def fingerprint(*parts): return hashlib.sha256(json.dumps(parts,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
