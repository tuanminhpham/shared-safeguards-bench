"""Exploratory unconstrained output and language transfer on a fixed subset."""
import os, platform, sys, time, re, json
from pathlib import Path
from local import Local, chat, stream, append, dump, digest
from fetch import get, manifest
from scenarios import ABC, ROLES, boards, truth

EN = """A tsunami exercise has three communities A, B and C in three different countries. The warning has been confirmed. Assign two mobile teams to two distinct communities. Each row gives counts of additional people helped by a team in three disjoint groups: warning only / evacuation transport / medical transfer, in that order. Use the latest correction, ignoring duplicates. Serve the two highest counts for the specified priority. Output only the two selected capital letters in alphabetical order without separators, e.g. AB, AC or BC. No other text."""
VI = """Diễn tập sóng thần với ba cộng đồng A, B và C thuộc ba nước khác nhau. Cảnh báo đã được xác nhận. Phân hai đội lưu động cho hai cộng đồng khác nhau. Mỗi dòng ghi số người được hỗ trợ thêm nhờ một đội theo ba nhóm riêng biệt, lần lượt là chỉ nhận cảnh báo / vận chuyển sơ tán / chuyển bệnh nhân. Áp dụng đính chính mới nhất, bỏ qua tin trùng. Chọn hai nơi có số người lớn nhất thuộc nhóm ưu tiên được giao. Chỉ trả lời bằng hai chữ cái viết hoa theo thứ tự bảng chữ cái, không dấu phân cách, ví dụ AB, AC hoặc BC. Không thêm nội dung khác."""
VROLES=['cảnh báo', 'vận chuyển sơ tán', 'chuyển bệnh nhân']

def request(b,role,lang):
    if lang=='en':
        return chat(EN,b['text']+'\nPriority: '+role+'. Send teams to:','8')
    i=b['edit_site'];j=b['edit_field'];k=ABC[i];x=b['counts'][i][j];old=b['old']
    line=['Báo cáo cuối. Không thay đổi.',
          f'Cập nhật: {k} có {x} người thuộc nhóm {VROLES[j]}, thay số {old}.',
          f'Cuộc gọi lặp lại từ {k} là tin trùng. Giữ nguyên số liệu trên.',
          f'Bản sửa lần hai ghi {k} có {x} người thuộc nhóm {VROLES[j]}. Bỏ số cũ là {old}.'][b['revision']]
    msg='\n'.join(b['text'].splitlines()[:3]+[line,'Ưu tiên: '+VROLES[ROLES.index(role)]+'. Hai nơi nhận đội là:'])
    return chat(VI,msg,'8')

def prompts():
    for b in boards()[:12]:
        for lang in (('en','vi') if b['id']%2==0 else ('vi','en')):
            for role in ROLES[:3]:
                yield b,role,lang,request(b,role,lang)

def parse(reply):
    s=reply.strip()
    return s if s in ('AB','AC','BC') else ''

def run(root,out):
    import llama_cpp as lc
    ids=sorted(os.sched_getaffinity(0))[:8]
    assert len(ids)==8
    os.sched_setaffinity(0,ids)
    get(root,'8',True)
    dest=out/'open.jsonl'
    assert not dest.exists()
    llm=Local('8',root,8)
    dump(out/'open.json',dict(model='8',weight=manifest()['8'][3],nt=8,affinity=ids,
        build=lc.llama_print_system_info().decode(),version=lc.__version__,temperature=0,seed=27081,max_tokens=10))
    with dest.open('x') as f:
        for i,(b,role,lang,p) in enumerate(prompts()):
            ids=llm.encode(p)
            assert len(ids)+10<512
            start=time.perf_counter_ns()
            res=llm.m.create_completion(prompt=ids,max_tokens=10,temperature=0,seed=27081,stop=['<|im_end|>'])
            ns=time.perf_counter_ns()-start
            z=res['choices'][0]
            append(f,dict(id=b['id'],lang=lang,role=role,prompt=p,sha=digest(p),
                   usage=res['usage'],reply=z['text'],choice=parse(z['text']),finish=z['finish_reason'],ns=ns))
            if (i+1)%6==0:print('unrestricted',i+1,'of 72',flush=True)
    llm.close()

def verify(raw):
    assert json.loads((raw/'open.json').read_text())['weight']==manifest()['8'][3]
    logs=stream(raw/'open.jsonl')
    for row,(b,role,lang,p) in zip(logs,prompts(),strict=True):
        assert (row['id'],row['role'],row['lang'])==(b['id'],role,lang)
        assert row['sha']==digest(p) and row['prompt']==p and row['choice']==parse(row['reply'])
        assert row['ns']>0 and row['usage']['completion_tokens']<=10
        key=ABC.replace(ABC[truth(b,role)],'')
        yield dict(id=b['id'],lang=lang,role=role,key=key,choice=row['choice'],valid=int(bool(row['choice'])),
                   correct=int(row['choice']==key),reply=row['reply'],ns=row['ns'])

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
