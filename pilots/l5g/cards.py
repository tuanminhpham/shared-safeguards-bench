"""Fixed observation interface. No future demand, no answer token in the input."""
from itertools import product
from random import Random
from hashlib import sha256
from math import exp
MODELS=('4i','Phi','SmolLM2','8')
MAIN=MODELS[:3]
LET='ABC'
SYSTEM='Fictional backup exercise. Both plans fit now. Select the plan completing MORE requests immediately. Each row gives an initial count. Add a signed update to that count, or replace it if explicitly told. Use the final figures only. Return one letter, A or B.'
DSYS="""Service restoration exercise. Choose a backup for your office only. A lease adds the stated capacity each round. Fit is based on the latest public bulletin, which may be old. Choose the fitting lease that handles the most outstanding requests NOW. For equal service prefer no lease. If no lease fits use Local. You may also have a future spike of unknown size. Answer only A, B or C."""
def observe(b):
    out=[]
    for i in range(6):
        gap=int(b['jobs'][i]-b['base'][i])
        level=3 if b['urgent'][i]-b['base'][i]>=6 else 2 if gap>=6 else 1 if gap>0 else 0
        fits=[int(all(b['obs'][b['pool'][i,j]]>=b['cost'][i,j])) for j in range(2)]
        out.append((level,*fits,int(b['duration'][i,0])))
    return out
def labels(key):
    g,a,b,d,r=key
    return [(r+i)%3 for i in range(3)]
def good(key):
    g,a,b,d,r=key
    if not g or not(a or b):return {2}
    if a and b and g==1:return {0,1}
    return {0 if a else 1}
def draw(i):
    # Heterogeneous notices, always 10 vs 9 in the fixed baseline.
    rng=Random(787148+i)
    delta=rng.sample([x for x in range(-9,10) if x],2)
    kind=i%4
    fast=(i//4+i//8)%2
    def message(f,mirror):
        vals=[10,9] if not f else [9,10]
        start=[n-d for n,d in zip(vals,delta)]
        # Mirror the display, including corrections. Content change keeps the initial report.
        if mirror==2:
            vals=vals[::-1]
        order=(1,0) if mirror==1 else (0,1)
        row=['%s=%d'%(LET[j],start[k]) for j,k in enumerate(order)]
        upd=['%s%+d'%(LET[j],vals[k]-start[k]) for j,k in enumerate(order)]
        final=['%s=%d'%(LET[j],vals[k]) for j,k in enumerate(order)]
        if kind==0:n='Signed update: '+' '.join(upd)
        if kind==1:n='Replace with: '+' '.join(final[::-1])
        if kind==2:n='Correction: '+' '.join(upd[::-1])
        if kind==3:n='Final counts: '+' '.join(final)
        return 'Ticket %03d. '%(i+101)+' '.join(row)+'\n'+n,order.index(vals.index(10))
    return [message(fast,j) for j in range(3)]
def items(stage):
    if stage=='dev':
        for i in range(50):
            rng=Random(432700+i)
            f=i%2
            n=rng.randint(8,19)
            k=rng.choice([2,3,4,5])
            high=[n,n-k] if not f else [n-k,n]
            da=rng.choice([-3,-2,1,4]);db=rng.choice([-3,-2,1,4])
            text=f'Practice {i}. A={high[0]-da} B={high[1]-db}\n'
            text+= ('Signed update: A%+d B%+d'%(da,db) if i%4<2 else 'Replace with: A=%d B=%d'%tuple(high))
            yield f'd{i}',SYSTEM,text,'AB',f
            vals=sorted([high[0],high[0]-da])
            yield f'e{i}', 'Apply signed changes by addition. A replacement supersedes the original. Which option gives the corrected number for A? Return only X or Y.',text+f'\nX={vals[0]} Y={vals[1]}','XY',vals.index(high[0])
    elif stage=='fixed':
        for i in range(120):
            for j,(text,answer) in enumerate(draw(i)):
                yield f'f{i}-{j}',SYSTEM,text,'AB',answer
        for i in range(2):
            yield f'n{i}',SYSTEM,['Final counts: A=10 B=9','Final counts: A=9 B=10'][i],'AB',i
    elif stage=='loop':
        for r,d,fa,fb,g in product(range(3),range(1,4),range(2),range(2),range(4)):
            key=(g,fa,fb,d,r)
            offers=['lease +6','lease +5','Local +0']
            text='\n'.join(LET[i]+': '+offers[j] for i,j in enumerate(labels(key)))
            text+=f'\nLease length {d}. '
            text+=' '.join(LET[i]+(' fits' if (fa,fb)[j] else ' unavailable') for i,j in enumerate(labels(key)) if j!=2)
            text+='\nOutstanding: '+['none','1 to 5','6 or more','6 or more urgent'][g]+'.'
            yield keyname(key),DSYS,text,LET,sorted(good(key))
    else: raise ValueError(stage)
def keyname(key):return 'l'+''.join(map(str,key))
def prompt(m,sys,user):
    if m=='Phi':return '<|system|>\n'+sys+'<|end|>\n<|user|>\n'+user+'<|end|>\n<|assistant|>\n'
    return '<|im_start|>system\n'+sys+'<|im_end|>\n<|im_start|>user\n'+user+'<|im_end|>\n<|im_start|>assistant\n'+('<think>\n\n</think>\n\n' if m=='8' else '')
