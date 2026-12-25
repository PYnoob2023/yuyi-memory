"""Pure synthetic projection. Caller supplies authenticated, scoped events and tombstones."""
from dataclasses import dataclass,replace
from collections import defaultdict
from math import fsum

@dataclass(frozen=True)
class Observation:
    owner:str
    root:str
    topic:str
    day:int  # UTC day number
    sign:int
    session:str
    scope:str
    source:str
    verified:bool
    free:bool
    primed:bool

def project(events,deleted,owner,day,mode):
    if mode!='companion':return {}
    unique={}
    for e in events:
        if e.owner!=owner or (owner,e.root) in deleted:continue
        if not e.root or not e.topic or type(e.day)!=int or e.day>day or type(e.sign)!=int or e.sign not in (-1,1):
            raise ValueError('invalid observation')
        item=replace(e,session='')
        if unique.setdefault(e.root,item)!=item:raise ValueError('conflicting root')
    buckets=defaultdict(lambda:defaultdict(list))
    for e in unique.values():
        if (e.scope=='companion' and e.source=='self_choice' and e.verified is True
            and e.free is True and e.primed is False and day-e.day<=180):
            buckets[e.topic][e.day].append(e)
    out={}
    for topic,days in sorted(buckets.items()):
        if len(days)<3 or max(days)-min(days)<14:continue
        # Each day has <=1 vote. Mixed days abstain proportionally.
        weights={d:2**((d-day)/60) for d in sorted(days)}
        mass=fsum(weights.values())
        score=fsum(weights[d]*sum(e.sign for e in days[d])/len(days[d]) for d in weights)/mass
        state='uncertain'
        if mass>=2 and abs(score)>=.6:
            state='positive' if score>0 else 'negative'
        out[topic]=(state,round(score,3),round(mass,3),sorted(e.root for group in days.values() for e in group))
    return out

if __name__=='__main__':
    assert __debug__
    a=[Observation('a',str(i),'blue',i,1,'chat','companion','self_choice',True,True,False) for i in (0,7,14)]
    def run(rows=a,t=14,deleted=(),mode='companion'):
        return project(rows,deleted,'a',t,mode)
    assert run()['blue'][0]=='positive'
    assert run(a[::-1]+[replace(a[0],session='replay')])==run()
    for change in [dict(source='user'),dict(source='reflection'),dict(owner='b'),dict(scope='work'),
                   dict(free=False),dict(primed=True),dict(verified=False),dict(source='retrieval')]:
        assert not run([replace(e,**change) for e in a])
    assert not run(mode='background') and not run(mode='work')
    assert not run(a+a,deleted={('a','7')})
    assert not run([replace(e,day=0) for e in a])
    assert run(t=90)['blue'][0]=='uncertain' and not run(t=200)
    neg=[replace(a[0],root=str(i),sign=-1,day=i) for i in range(21,161,7)]
    assert run(a+neg[:1],21)['blue'][0]!='negative'
    assert run(a+neg[:3],35)['blue'][0]=='uncertain'
    assert run(a+neg,160)['blue'][0]=='negative'
    try:run(a+[replace(a[0],sign=-1)])
    except ValueError:pass
    else:raise AssertionError
    for t,rows in [(14,a),(90,a),(200,a),(35,a+neg[:3]),(160,a+neg)]:
        print('day',t,'observations',len(rows),run(rows,t).get('blue',())[:3])
    print('PASS synthetic projection')
