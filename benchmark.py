"""每题最多三次远程请求，独立保存首轮输出，可零费用重算指标。"""
from planner import *
import argparse
from copy import deepcopy
CASES=[
 ('低预算古迹',dict(interest='古迹')),
 ('双必去',dict(budget=1200,must=['黄鹤楼','湖北省博物馆'])),
 ('雨天室内',dict(weather='模拟雨天',budget=900)),
 ('独自寻味',dict(days=2,people=1,budget=340,interest='美食')),
 ('慢游排除',dict(days=1,budget=160,avoid=['东湖听涛景区'],pace='慢游')),
 ('三人晚出发',dict(people=3,budget=1440,start=11,interest='古迹')),
 ('跨周闭馆',dict(days=2,date='2027-01-03',budget=2000,pace='慢游',must=['东湖听涛景区','湖北省博物馆'])),
 ('预算不足',dict(budget=839)),
 ('雨天必去户外',dict(weather='模拟雨天',must=['黄鹤楼'],budget=2000)),
 ('五天街区',dict(days=5,budget=2400,interest='街区',avoid=['江汉路步行街']))]
F=ROOT/'experiments'
def inputs(i):
    q=dict(BASE,date='2027-01-05')
    q.update(CASES[i-1][1])
    return q
def collect():
    path=F/'responses.jsonl'
    requests=0
    with path.open('x',encoding='utf8') as f:
        for i in range(1,11):
            q=inputs(i)
            P=catalog()
            data=[q,fixed(q),[[k,p['name'],p['area'],p['tag'],p['price']] for k,p in P.items()]]
            prompt='规划武汉行程，按天输出 {"days":[[1,2],[3,4]]}，每项是景点整数编号。每天1至2站，慢游每天1站，不能重复。遵守预算、必去和排除。周一场馆闭馆，模拟雨天仅场馆。若无解也提交最接近的候选供检查。'
            for stage in ['A','B','审核']:
                msg=prompt
                payload=data
                if stage=='B':msg+=' 作为行程规划师，先计算人均门票余额，核对日期，优先满足时间窗口窄的地点，再安排邻近地点。'
                if stage=='审核':
                    msg='作为质量审核员，检查预算、必去点和天气，给出修改建议与可替换的景点编号，返回 {"advice":"短建议","prefer":[1,2]}'
                    payload=[data,previous]
                requests+=1
                assert requests<=30
                usage=[]
                start=time.perf_counter()
                try:
                    result=ask(msg,payload,usage)
                    if not isinstance(result,dict):result={}
                except Exception as e:
                    result={'error':type(e).__name__}
                previous=result
                f.write(dump(dict(case=i,stage=stage,q=q,answer=result,tokens=sum(usage),ms=round((time.perf_counter()-start)*1000),at=dt.datetime.now().isoformat()))+'\n')
                f.flush()
                print(requests,stage,sum(usage),flush=True)
                if requests==2 and not usage:raise RuntimeError('接口未返回用量，停止请求')
if __name__=='__main__' and '--paid' in __import__('sys').argv:collect()
