from planner import *
from tempfile import TemporaryDirectory
def fail(*args):raise TimeoutError
def suite(db):
    rows=[]
    base=dict(BASE,date='2027-01-05',interest='古迹')
    def check(label,condition,**params):
        q=dict(base,**params.pop('q',{}))
        s=run(q,db=db,**params)
        passed=bool(condition(s))
        if s['status']=='通过':
            passed &= s['total']<=q['budget'] and len(set(p['id'] for p in s['route']))==len(s['route'])
        rows.append(dict(test=label,passed=passed,run=s))
        assert passed,label
    ok=lambda s:s['status']=='通过'
    no=lambda s:s['status']=='未通过'
    for d in range(1,6):
        for p in [1,2,3,4]:
            check(f'{d}天{p}人费用与天数',lambda s:ok(s) and len(set(x['day'] for x in s['route']))==d and s['fees']['住宿']==180*((p+1)//2)*(d-1) and s['fees']['餐饮']==60*p*d,q=dict(days=d,people=p,budget=6000))
    for b in [0,500,839,840,850,1600]:
        check(f'预算 {b}',no if b<840 else ok,q=dict(budget=b))
    for k,v in [('days',0),('days',6),('budget',-1),('people',11),('people',0),('date','非法'),('must',['不存在']),('start',7)]:
        check('拦截 '+k+str(v),lambda s:s['status']=='输入无效',q={k:v})
    for tag in ['美食','场馆','自然','街区','古迹','购物']:
        check('偏好 '+tag,lambda s:ok(s) and s['route'][0]['tag']==tag,q=dict(interest=tag,budget=3000))
    check('超支修复',lambda s:ok(s) and s['round']==2)
    check('保留黄鹤楼',lambda s:ok(s) and s['route'][0]['name']=='黄鹤楼',q=dict(must=['黄鹤楼'],budget=2000))
    check('排除黄鹤楼',lambda s:ok(s) and not any(x['name']=='黄鹤楼' for x in s['route']),q=dict(avoid=['黄鹤楼']))
    check('模拟雨天',lambda s:ok(s) and all(x['tag']=='场馆' for x in s['route']),q=dict(weather='模拟雨天'))
    check('周一与雨天冲突',no,q=dict(date='2027-01-04',weather='模拟雨天'))
    check('天气超时',lambda s:ok(s) and len(s['warnings'])>0,q=dict(weather='实时预报'),forecast_fn=fail)
    check('模型超时',lambda s:ok(s) and not s['online'] and s['warnings'],ai=True,model=fail)
    check('重复景点修复',lambda s:ok(s) and s['round']>1,ai=True,model=lambda *_:dict(days=[[1,1],[2],[3]]))
    check('慢游',lambda s:ok(s) and len(s['route'])==3,q=dict(pace='慢游'))
    check('最近记录回读',lambda s:history(db)[0]==s)
    P=catalog(db)
    for word,amount in [('两千',2000),('一千五',1500),('三百五十',350),('一万二',12000),('两千零五',2005),('九百',900),('三千五百',3500),('八百五',850),('1500',1500),('五千',5000)]:
        q=parse('预算'+word+'元',base,False,P)[0]
        check('中文预算 '+word,lambda s:s['request']['budget']==amount,q=q)
    for word in ['不去','不要','不想去','不想看','别去','避开','跳过','排除','取消','不喜欢']:
        q=parse(word+'黄鹤楼',base,False,P)[0]
        check(word+'黄鹤楼',lambda s:'黄鹤楼' in s['request']['avoid'] and '黄鹤楼' not in s['request']['must'] and ok(s),q=q)
    for word,name in [('东湖','东湖听涛景区'),('省博','湖北省博物馆'),('长江大桥','武汉长江大桥'),('磨山','东湖磨山景区'),('江汉路','江汉路步行街')]:
        q=parse('想去'+word,base,False,P)[0]
        check('别名 '+word,lambda s:name in s['request']['must'] and ok(s),q={**q,'budget':5000})
    for dt0 in ['2027-01-03','2027-01-10','2027-01-17','2027-01-24','2027-01-31']:
        check('跨周 '+dt0,lambda s:ok(s) and [x['id'] for x in s['route']]==[3,2],q=dict(date=dt0,days=2,pace='慢游',budget=2000,must=['东湖听涛景区','湖北省博物馆'],interest='自然'))
    for g in 'ABC':
        check('慢游同判 '+g,lambda s:('站数' in dump(s['trace']) and (ok(s) if g=='C' else no(s))),group=g,ai=True,model=lambda *_:dict(days=[[1,2]]),q=dict(days=1,pace='慢游',budget=2000))
    for label,price in [('经济',630),('标准',840),('品质',1540)]:
        for delta in [-1,0]:
            check(label+'预算边界 '+str(delta),no if delta<0 else ok,q=dict(level=label,budget=price+delta))
    for i in [1,2,3,4,5]:
        check('错误编号 '+str(i),lambda s:not s['online'] and ok(s),ai=True,model=lambda *_:dict(days=[[100+i]]),q=dict(days=1))
    for i in range(1,6):
        check('必去数量超出 '+str(i),no,q=dict(days=i,pace='慢游',budget=6000,must=[P[j]['name'] for j in range(1,i+2)]))
    check('必去排除冲突',lambda s:s['status']=='输入无效',q=dict(must=['黄鹤楼'],avoid=['黄鹤楼']))
    assert len(rows)==100
    return rows
def test_cases(tmp_path):suite(tmp_path/'test.db')
if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        rows=suite(Path(tmp)/'db')
        (ROOT/'tests'/'tests.jsonl').write_text(''.join(dump(r)+'\n' for r in rows),encoding='utf8')
        print(len(rows),'passed')
