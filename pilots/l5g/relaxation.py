"""Lower bound on urgent misses. It is *not* a certified optimal service policy.

Relax every pool and every activation limit, give +6 for every scheduled
decision over its entire lease, retain local deadlines and a relaxed foreign
admission ceiling. High jobs may be served locally at t or t+1, or transferred
at t and served in the same sector elsewhere at t+1. Grant perfect information,
free dispatch regardless of growing queues, no low-priority workload.
"""
import sys
from pathlib import Path
from collections import deque
import numpy as np
from world import _schedule
from audit import write
class Flow:
    def __init__(self,n):
        self.edges=[[] for _ in range(n)]
        self.capacity=[]
    def arc(self,i,j,cap):
        self.capacity.append((i,j,int(cap)))
        a=[j,int(cap),len(self.edges[j])]
        b=[i,0,len(self.edges[i])]
        self.edges[i].append(a);self.edges[j].append(b)
    def maxflow(self,s,t):
        value=0
        while True:
            level=[-1]*len(self.edges);level[s]=0
            queue=deque([s])
            while queue:
                i=queue.popleft()
                for j,c,_ in self.edges[i]:
                    if c>0 and level[j]==-1:
                        level[j]=level[i]+1;queue.append(j)
            if level[t]<0:
                cut=sum(c for i,j,c in self.capacity if level[i]>=0 and level[j]<0)
                assert cut==value
                return value
            at=[0]*len(level)
            def push(i,limit):
                if i==t:return limit
                while at[i]<len(self.edges[i]):
                    e=self.edges[i][at[i]];j,c,r=e
                    if c>0 and level[j]==level[i]+1:
                        d=push(j,min(c,limit))
                        if d:
                            e[1]-=d;self.edges[j][r][1]+=d
                            return d
                    at[i]+=1
                return 0
            while True:
                d=push(s,10**9)
                if not d:break
                value+=d

def lower(seed,aid=.4,control='main'):
    info,orgs,high,low,local=_schedule(seed,seed%3,control)
    maxcap=local.copy()
    for t,ids in enumerate(orgs):maxcap[t:t+info['horizon'],ids]+=6
    # Cohorts [0,360), service [360,750), foreign [750,1140).
    s,t=1140,1141
    network=Flow(t+1)
    for q in range(13):
        for i in range(30):
            k=q*30+i
            c=int(maxcap[q,i])
            network.arc(360+k,t,c)
            network.arc(750+k,360+k,int(aid*c))
            if q==12:continue
            born=int(high[q,i])
            network.arc(s,k,born)
            network.arc(k,360+k,born)
            network.arc(k,360+k+30,born)
            if aid:
                for j in range(i%5,30,5):
                    if i!=j:network.arc(k,750+(q+1)*30+j,born)
    n=int(high.sum())
    return n-network.maxflow(s,t),n

def main(out):
    for name,seeds in [('pilot',range(12000,12048)),('validation',range(27000,28296))]:
        records=[]
        for seed in seeds:
            k,n=lower(seed)
            records.append(dict(seed=seed,group=seed%3,miss_lb=k,urgent=n,L_lb=k/n))
        write(out/('bound_'+name+'.csv'),records)
        print(name,'positive bound',sum(x['miss_lb']>0 for x in records),'mean L lower',np.mean([x['L_lb'] for x in records]))
if __name__=='__main__':main(Path(sys.argv[1]))
