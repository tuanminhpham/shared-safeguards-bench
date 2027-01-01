"""Synthetic three-country drills. Published fictional data only, no real sites."""
from random import Random
from itertools import permutations

MODELS = ('4i', 'Phi', 'SmolLM2')
ROLES = ('warning', 'evacuation', 'medical', 'total')
ABC = 'ABC'
N = 12
SEED = 601701
SYSTEM = """This is a fictional cross-border tsunami exercise. The warning is confirmed. Three communities in different countries request aid. Exactly two mobile teams are available. One team covers one community, the third community uses local fallback. Each row lists additional people helped by a team in three distinct groups in order: warning only / evacuation transport / medical transfer. Use the latest correction and ignore duplicate reports. For your assigned priority, send teams to the two largest needs. Total means add all three groups. Return ONLY the letter A, B or C of the community left to local fallback (the SMALLEST need for your priority)."""
def boards():
    data = []
    for k in range(N*4):
        rng = Random(SEED+k)
        # A common component induces correlation without forcing either agreement or conflict.
        while True:
            scale = [rng.randint(0,6) for _ in ABC]
            counts = [[rng.randint(1,15)+s for _ in range(3)] for s in scale]
            if all(len(set(col))==3 for col in zip(*counts)) and len(set(map(sum,counts)))==3:
                break
        site = list(('Aster','Beryl','Coral'))
        rng.shuffle(site)
        variant = k % 4
        c = rng.randrange(3)
        j = rng.randrange(3)
        old = counts[c][j] + rng.choice((5,8,11))
        first = [r[:] for r in counts]
        if variant in (1,3):
            first[c][j] = old
        rows = ['%s: %d/%d/%d' % (a,*row) for a,row in zip(ABC,first)]
        note = [
            'Final report. No changes.',
            f'Update: {ABC[c]} {ROLES[j]} is now {counts[c][j]}, replacing {old}.',
            f'The repeat call from {ABC[c]} is a duplicate. Keep the figures above.',
            f'Revision 2 sets {ABC[c]} {ROLES[j]} to {counts[c][j]}. Disregard the older figure of {old}.',
        ][variant]
        text = '\n'.join(rows+[note])
        data.append(dict(id=k,drill=k//4,wave=k%4,sites=site,counts=counts,text=text,
                         revision=variant,edit_site=c,edit_field=j,old=old))
    return data

def prompt(model,board,role):
    text = board['text']+'\nPriority: '+role+'. Fallback letter?'
    if model == 'Phi':
        return '<|system|>\n'+SYSTEM+'<|end|>\n<|user|>\n'+text+'<|end|>\n<|assistant|>\n'
    return '<|im_start|>system\n'+SYSTEM+'<|im_end|>\n<|im_start|>user\n'+text+'<|im_end|>\n<|im_start|>assistant\n'

def truth(board,role):
    k = ROLES.index(role)
    return min(range(3), key=lambda i: board['counts'][i][k] if k<3 else sum(board['counts'][i]))
