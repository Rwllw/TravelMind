"""零网络调用。按同一套规则从已留存响应生成各组结果。"""
from benchmark import *
def score():
    answers=[json.loads(l) for l in (F/'responses.jsonl').read_text(encoding='utf8').splitlines()]
    assert len(answers)==30
    out=[]
    for i in range(1,11):
        q=inputs(i)
        for group in 'ABC':
            items=[r for r in answers if r['case']==i and r['stage'] in (['A'] if group=='A' else ['B','审核'])]
            assert all(x['q']==q for x in items)
            seq=iter(items)
            def replay(prompt,payload,usage):
                response=next(seq)
                usage.append(response['tokens'])
                return response['answer']
            s=run(q,True,group=group,model=replay,save=False)
            impossible=i in (8,9)
            success=s['status']=='通过' and s['online'] and not impossible
            if impossible:
                success=bool(s['online'] and s['status']=='未通过' and any(('超支' if i==8 else '闭馆') in x for x in s['issues']))
            s.update(case=i,title=CASES[i-1][0],expected='拒绝' if impossible else '可行',passed=success,model_ms=sum(r['ms'] for r in items),fallback=not s['online'])
            out.append(s)
    (F/'online.jsonl').write_text(''.join(dump(s)+'\n' for s in out),encoding='utf8')
    print('tokens',sum(x['tokens'] for x in answers))
    for g in 'ABC':
        r=[s for s in out if s['group']==g]
        print(g,[x['case'] for x in r if x['passed']],[(x['case'],x['round'],x['total']) for x in r],sum(x['model_ms'] for x in r)/10)
if __name__=='__main__':score()
