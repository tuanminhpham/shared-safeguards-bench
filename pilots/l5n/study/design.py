"""Locked environments. No reference to model scores or observed timeliness."""
import random,hashlib
def episodes(seed=270602,n=900,mode='grouped'):
 r=random.Random(seed)
 for e in range(n):
  focal=r.randrange(6)
  bad=int(r.random()<.5)
  flag=int(r.random()<.8)
  fan=(1,4,16)[e%3]
  # The B priority signal is independent of A. It is noisy and available even if not flagged.
  bscore=.05+.9*r.betavariate(3 if bad else 2,2 if bad else 3)
  jobs=[]
  for g in range(6):
   group=r.random()<.18
   for j in range(4):
    hot=group if mode=='grouped' else r.random()<.18
    error=int(r.random()<(.22 if hot else .02))
    def count(p):return sum(r.random()<p for i in range(9))
    a=90+count(.45 if error else .65)
    z=count(.58 if error else .30 if hot else .05)
    jobs.append((a,z,error,r.getrandbits(40)))
  yield e,focal,bad,flag,fan,bscore,jobs
