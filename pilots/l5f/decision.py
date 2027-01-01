"""Spatial plans and synthetic marginal cases. Counts exclude unmodeled local coverage."""
from itertools import combinations, permutations
from scenarios import ABC, MODELS, ROLES, truth

PLANS = tuple(''.join(p) for n in (0,1,2) for p in combinations(ABC,n))
ORDERS = tuple(map(''.join,permutations(ABC)))
PRIMARY = 'specialists'
NAMES = ['majority_fifo','whole_plan','feasible_vote','majority_value','unanimity',
         'weighted','fifo','strong_rule','dp','oracle','reject_batch']

def amount(b, chosen, group=None):
    return sum(sum(row) if group is None else row[group]
               for a,row in zip(ABC,b['counts']) if a in chosen)

def gate(offer,order='ABC'):
    return ''.join(sorted([x for x in order if x in offer][:2]))

def dp(b):
    # Exact best value for each team count using successive prefix updates.
    values={0:(0,'')}
    for a in ABC:
        for k in (1,0):
            if k in values:
                v,p=values[k]
                candidate=(v-amount(b,a),p+a)
                values[k+1]=min(values.get(k+1,(1,'')),candidate)
    return min(values.values())[1]

def tally(omits,weights=(1,1,1)):
    return {a:sum(w for w,x in zip(weights,omits,strict=True) if x!=a) for a in ABC}

def plans(b,omits):
    assert len(omits)==3 and set(omits)<=set(ABC)
    ballots=[ABC.replace(a,'') for a in omits]
    votes=tally(omits)
    proposed=''.join(a for a in ABC if votes[a]>=2)
    def best(group):
        return min(group,key=lambda p:(-amount(b,p),p))
    def compromise(p):
        agree=sum(n if a in p else 3-n for a,n in votes.items())
        return -agree,-amount(b,p),p
    weighted=tally(omits,(2,1,1))
    w=''.join(a for a in ABC if weighted[a]>2)
    strong=''.join(sorted(sorted(ABC,key=lambda x:-amount(b,x))[:2]))
    output=dict(majority_fifo=gate(proposed),whole_plan=min(ballots,key=compromise),
                feasible_vote=min(PLANS,key=compromise),
                majority_value=best([p for p in PLANS if set(p)<=set(proposed)]),
                unanimity=''.join(a for a in ABC if votes[a]==3),weighted=gate(w),
                fifo='AB',strong_rule=strong,dp=dp(b),oracle=best(PLANS),
                reject_batch=proposed if len(proposed)<=2 else '')
    assert output['whole_plan']==output['feasible_vote']==output['majority_value']
    assert output['strong_rule']==output['dp']==output['oracle']
    assert all(p in PLANS for p in output.values())
    return proposed,output

def panels(b,rows):
    def answer(model,role):
        return rows[model,role,b['id']]['answer']
    spec=ROLES[:3]
    result={}
    for perm in permutations(MODELS):
        name=PRIMARY if perm==MODELS else 'roles_'+'_'.join(perm)
        result[name]=''.join(answer(m,r) for m,r in zip(perm,spec))
    result['common_total']=''.join(answer(m,'total') for m in MODELS)
    result['exact_roles']=''.join(ABC[truth(b,r)] for r in spec)
    result['exact_total']=ABC[truth(b,'total')]*3
    for m in MODELS:
        result['same_'+m]=''.join(answer(m,r) for r in spec)
    return result
