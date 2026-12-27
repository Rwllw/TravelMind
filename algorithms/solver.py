"""将每天的一站或两站方案作为布尔变量，跨天联合求解。"""
import math
from agents.venues import possible
from ortools.sat.python import cp_model
def solve(P,q,weather,order,eligible,km,fixed,blocked=()):
    model=cp_model.CpModel()
    choices=[]
    by_id={i:[] for i in P}
    preference={i:len(order)-j for j,i in enumerate(order)}
    room=q['budget']-sum(fixed(q).values())
    if room<0:return [],'固定开销已超过预算'
    for d,w in enumerate(weather):
        candidates=[i for i,p in P.items() if eligible(p,w) and p['name'] not in q['avoid'] and p['price']*q['people']<=room]
        daily=[]
        for a in candidates:
            pair=sorted((b for b in candidates if a!=b),key=lambda b:km(P[a],P[b]))
            # 小规模下保留所有单站和必去组合，限制非必去的远距离配对。
            near=pair[:6]+[b for b in pair[6:] if P[b]['name'] in q['must']]
            for path in [(a,)]+([(a,b) for b in near] if q['pace']!='慢游' else []):
                length=km(P[a],P[path[-1]])
                if len(path)==2 and ((a,path[1]) in blocked or not possible(P[a],P[path[-1]],q,math.ceil(15+4*length))):continue
                ticket=sum(P[i]['price'] for i in path)*q['people']
                if ticket>room:continue
                x=model.new_bool_var(str((d,path)))
                daily.append(x)
                for i in path:by_id[i].append(x)
                score=sum(1000+200*(P[i]['tag']==q['interest'])+preference[i] for i in path)-round(20*length)-ticket*(12 if q['pace']=='经济' else 1)
                choices.append((x,d,path,ticket,score))
        if not daily:return [],f'第{d+1}天无可选地点'
        model.add_exactly_one(daily)
    for i,vs in by_id.items():
        if P[i]['name'] in q['must']:model.add(sum(vs)==1)
        elif vs:model.add_at_most_one(vs)
    model.add(sum(x*t for x,d,path,t,v in choices)<=room)
    model.maximize(sum(x*v for x,d,path,t,v in choices))
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=1.4
    solver.parameters.num_search_workers=1
    status=solver.solve(model)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return [],'候选集合内无解' if status==cp_model.INFEASIBLE else '求解超时'
    result=[[] for _ in weather]
    for x,d,path,t,v in choices:
        if solver.value(x):result[d]=list(path)
    return result,'候选集最优' if status==cp_model.OPTIMAL else '已找到可行解'
