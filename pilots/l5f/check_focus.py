"""Check focused prompt numbers and site identity directly, independently of analysis."""
from csv import DictReader
from pathlib import Path
from ast import literal_eval
import re,sys,json
from crosscheck import audit_board,read_board,user_text

def run(raw,out):
    letters='ABC'
    base={}
    for line in (raw/'4i.jsonl').read_text().splitlines():
        r=json.loads(line)
        if r['role']=='warning':
            base[r['id']]=read_board(user_text(r['prompt'],'4i'),'warning',r['id'])
    rows={}
    for model,col in [('4i',0),('Phi',1),('SmolLM2',2),('8',2)]:
        for line in (raw/('focus-'+model+'.jsonl')).read_text().splitlines():
            r=json.loads(line)
            i=r['id'];s=r['shift']
            order=['ABC','BCA'][s]
            prompt_counts=re.findall(r'([ABC])\) (\d+) people',r['prompt'])
            assert len(prompt_counts)==3
            for j,(letter,n) in enumerate(prompt_counts):
                assert letter==letters[j] and int(n)==base[i][order[j]][col]
            chosen=order[r['logits'].index(max(r['logits']))]
            assert chosen==r['answer']
            rows[model,i,s]=chosen
    assert len(rows)==384
    for filename,third in [('focus_boards','SmolLM2'),('upgrade_boards','8')]:
        hits=[set(),set()]
        with open(out/(filename+'.csv')) as f:records=list(DictReader(f))
        assert len(records)==len({(r['id'],r['shift']) for r in records})==96
        for r in records:
            i=int(r['id']);s=int(r['shift'])
            omissions=''.join(rows[m,i,s] for m in ('4i','Phi',third))
            correct=sum(base[i][ch][j]==min(site[j] for site in base[i].values())
                        for j,ch in enumerate(omissions))
            result=audit_board(omissions,base[i])
            assert int(r['correct'])==correct and r['omissions']==omissions
            for k in ['gated','whole','gated_miss','whole_miss','optimal_miss']:
                assert r[k]==str(result[k])
            conflict=len(result['proposed'])==3
            assert int(r['conflict'])==conflict
            if conflict and correct==3:hits[s].add(i)
        print(filename,'conflicts with all roles correct in BOTH orders',sorted(hits[0]&hits[1]))

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
