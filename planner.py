from agents.intent import merge
from agents.venues import enrich,slot
from algorithms.solver import solve
import datetime as dt, json, math, sqlite3, time, uuid, tomllib, re
from contextlib import closing
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from langgraph.graph import StateGraph, START, END

ROOT=Path(__file__).parent
DB=ROOT/'trips3.db'
TODAY=lambda:dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
BASE=dict(days=3,people=2,budget=850,interest='自然',must=[],avoid=[],pace='均衡',start=9,weather='不限制')
def default():
    return dict(BASE,date=str(TODAY()+dt.timedelta(days=1)))
def dump(x):
    return json.dumps(x,ensure_ascii=False,default=str)
def catalog(db=DB):
    with closing(sqlite3.connect(db)) as c:
        c.execute('CREATE TABLE IF NOT EXISTS places(id INTEGER PRIMARY KEY,name TEXT,lat REAL,lon REAL,area TEXT,tag TEXT,price INTEGER)')
        c.executemany('INSERT OR IGNORE INTO places VALUES(?,?,?,?,?,?,?)',[(i,*s.split()) for i,s in enumerate((ROOT/'data'/'wuhan.tsv').read_text(encoding='utf8').splitlines(),1)])
        c.commit()
        c.row_factory=sqlite3.Row
        return {r['id']:enrich(dict(r)) for r in c.execute('SELECT * FROM places ORDER BY id')}
def history(db=DB):
    with closing(sqlite3.connect(db)) as c:
        c.execute('CREATE TABLE IF NOT EXISTS trips(id TEXT PRIMARY KEY,data TEXT)')
        return [json.loads(x[0]) for x in c.execute('SELECT data FROM trips ORDER BY rowid DESC LIMIT 50')]
def ask(prompt,data,usage):
    key=tomllib.loads((ROOT/'.streamlit/secrets.toml').read_text(encoding='utf-8-sig'))['DEEPSEEK_API_KEY'].strip()
    body=dict(model='deepseek-flash',thinking={'type':'disabled'},temperature=0,max_tokens=750,response_format={'type':'json_object'},messages=[dict(role='system',content=prompt+' 仅返回JSON对象。'),dict(role='user',content=dump(data))])
    req=Request('https://api.deepseek.com/chat/completions',dump(body).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+key})
    with urlopen(req,timeout=35) as r: result=json.load(r)
    usage.append(result['usage']['total_tokens'])
    return json.loads(result['choices'][0]['message']['content'])
def parse(text,q,ai,places):
    q=q.copy()
    names=[a['name'] for a in places.values()]
    usage=[]
    if ai:
        obj=ask('在原武汉行程上修改，仅输出有变化的字段。days 1-5, people 1-10, budget整数, start 8-11, date YYYY-MM-DD, must和avoid是完整景点名数组, interest为自然/场馆/古迹/美食/街区/购物, pace为均衡/经济/慢游, weather为不限制/模拟雨天/实时预报。', [q,text,names],usage)
        q.update({k:v for k,v in obj.items() if k in q})
    if not ai:q=merge(text,q,names)
    validate(q,places)
    return q,sum(usage)
def validate(q,places):
    if q.get('level','标准') not in ('经济','标准','品质'):raise ValueError('level')
    dt.date.fromisoformat(q['date'])
    for k,a,b in [('days',1,5),('people',1,10),('budget',0,100000),('start',8,11)]:
        if type(q[k])!=int or not a<=q[k]<=b:raise ValueError(k)
    for k,v in [('pace',['经济','均衡','慢游']),('weather',['实时预报','不限制','模拟雨天']),('interest',['自然','场馆','美食','街区','古迹','购物'])]:
        if q[k] not in v:raise ValueError(k)
    for k in ['must','avoid']:
        if not isinstance(q[k],list) or not set(q[k])<={p['name'] for p in places.values()}:raise ValueError(k)
    if set(q['must'])&set(q['avoid']):raise ValueError('冲突')
def forecast():
    params=dict(latitude=30.55,longitude=114.30,timezone='Asia/Shanghai',forecast_days=16,daily='precipitation_probability_max,temperature_2m_max')
    with urlopen('https://api.open-meteo.com/v1/forecast?'+urlencode(params),timeout=9) as r:d=json.load(r)['daily']
    return dict(zip(d['time'],zip(d['precipitation_probability_max'],d['temperature_2m_max'])))
def road(a,b):
    pair=';'.join(f"{p['lon']},{p['lat']}" for p in [a,b])
    with urlopen('https://router.project-osrm.org/route/v1/driving/'+pair+'?overview=full&geometries=geojson',timeout=9) as r:
        z=json.load(r)['routes'][0]
    return dict(km=round(z['distance']/1000,1),minutes=math.ceil(z['duration']/60),path=z['geometry']['coordinates'],source='OSRM')
def km(a,b):
    return round(math.hypot((a['lat']-b['lat'])*111,(a['lon']-b['lon'])*96),2)
def fixed(q):
    d,p=q['days'],q['people']
    room,food,traffic={'经济':(120,50,15),'标准':(180,60,20),'品质':(350,100,40)}[q.get('level','标准')]
    return {'住宿':room*((p+1)//2)*(d-1),'餐饮':food*p*d,'市内交通':traffic*p*d}
def eligible(p,w):
    return (not w['rain'] or p['tag']=='场馆') and dt.date.fromisoformat(w['date']).weekday() not in p['closed']
def audit(q,route,weather,total):
    issues=[]
    if total>q['budget']:issues.append('超支 '+str(total-q['budget'])+' 元')
    names=[p['name'] for p in route]
    if len(set(names))!=len(names):issues.append('重复')
    if set(q['must'])-set(names):issues.append('缺必去点')
    if set(q['avoid'])&set(names):issues.append('包含排除点')
    for day,w in enumerate(weather,1):
        ps=[p for p in route if p['day']==day]
        if not ps or len(ps)>(1 if q['pace']=='慢游' else 2):issues.append(f'第{day}天站数异常')
        end=0
        for p in ps:
            if not eligible(p,w):issues.append('雨天或闭馆冲突')
            if p['hour']<slot(p,q) or p['hour']+p['duration']>p['closing'] or p['hour']*60<end+p['transfer']:issues.append('时间冲突')
            end=(p['hour']+p['duration'])*60
    return sorted(set(issues))

def run(q,ai=False,db=DB,group='C',notify=lambda x:None,forecast_fn=forecast,model=ask,roads=False,parent='',save=True):
    start=time.perf_counter()
    trace,usage,warnings=[],[],[]
    P=catalog(db)
    weather=[]
    lookup={}
    blocked=set()
    def log(node,data):
        rec=dict(node=node,ms=round(1000*(time.perf_counter()-start)),data=data,tokens=sum(usage))
        trace.append(rec)
        notify(rec)
    def model_call(prompt,data):
        try:return model(prompt,data,usage)
        except Exception as e:
            warnings.append('模型调用失败 '+type(e).__name__)
            return {}
    def analyse(s):
        try:validate(q,P)
        except (ValueError,KeyError,TypeError):
            log('需求分析','输入无效')
            return dict(s,status='输入无效')
        log('需求分析',q)
        return dict(s,status='进行中')
    def retrieve(s):
        fc={}
        if q['weather']=='实时预报':
            try:fc=forecast_fn()
            except Exception as e:warnings.append('天气接口失败 '+type(e).__name__)
        for i in range(q['days']):
            d=dt.date.fromisoformat(q['date'])+dt.timedelta(days=i)
            rain,temp=fc.get(str(d),(None,None))
            if q['weather']=='实时预报' and rain is None:warnings.append(str(d)+' 无预报，未限制户外')
            weather.append(dict(date=str(d),rain=q['weather']=='模拟雨天' or (rain is not None and rain>=60),prob=rain,temp=temp,monday=d.weekday()==0))
        log('信息检索',dict(source='SQLite · 武汉',size=len(P),weather=weather))
        order=list(P)
        raw=[]
        if ai:
            task='按天分组给武汉游客排景点。days为天数，每天1到2站，慢游每天一站，使用不重复整数编号。返回 {"days":[[1,2],[3,4]]}。'
            if group!='A':task+=' 核算固定开销后按全员门票余额筛选，雨天仅场馆，周一场馆关闭，兼顾必去、避开和相邻距离。'
            reply=model_call(task,[q,weather,fixed(q),[[i,p['name'],p['area'],p['tag'],p['price']] for i,p in P.items()]])
            raw=reply.get('days',[]) if isinstance(reply,dict) else []
            if not isinstance(raw,list) or len(raw)!=q['days'] or any(not isinstance(r,list) or not 1<=len(r)<=2 or any(type(i)!=int or i not in P for i in r) for r in raw):
                raw=[]
                warnings.append('无有效模型方案，采用规则')
            else:order=list(dict.fromkeys([i for day in raw for i in day]+order))
        log('候选方案',raw or '本地排序')
        return dict(s,order=order,raw=raw)
    def plan(s):
        k=s['round']+1
        route=[]
        used=set()
        forced=None
        if k>1:
            forced,reason=solve(P,q,weather,s['order'],eligible,km,fixed,blocked)
            log('联合约束求解',dict(result=reason,plan=forced))
            if not forced:
                return dict(s,round=k,halt=reason)

        cap=1 if q['pace']=='慢游' or k==3 else 2
        days=sorted(range(q['days']),key=lambda d:not weather[d]['rain'])
        for d in days:
            prev=None
            initial=forced if forced else s['raw'] if k==1 else []
            for j in range(len(initial[d]) if initial else cap):
                if initial:
                    p=P[initial[d][j]]
                else:
                    candidates=[p for p in P.values() if p['id'] not in used and p['name'] not in q['avoid'] and eligible(p,weather[d])]
                    if not candidates:break
                    def score(p):
                        distance=km(prev,p) if prev else 0
                        cost=p['price'] if k>1 or q['pace']=='经济' else 0
                        return (p['name'] not in q['must'],cost,distance+3*(p['tag']!=q['interest'])+s['order'].index(p['id'])/12)
                    p=min(candidates,key=score)
                used.add(p['id'])
                leg=dict(km=0,minutes=0,source='起点',path=[])
                if prev:
                    key=(prev['id'],p['id'])
                    if roads and key not in lookup:
                        try:lookup[key]=road(prev,p)
                        except Exception:warnings.append('路网失败，改用直线估计')
                        time.sleep(1)
                    distance=km(prev,p)
                    leg=lookup.get(key,dict(km=distance,minutes=math.ceil(15+distance*4),source='直线估计',path=[]))
                hour=slot(p,q,bool(j))
                if prev:hour=max(hour,route[-1]['hour']+prev['duration']+math.ceil(leg['minutes']/60))
                route.append(dict(p,day=d+1,hour=hour,transfer=leg['minutes'],leg=leg))
                prev=p
        route.sort(key=lambda p:(p['day'],p['hour']))
        log('行程规划',dict(round=k,route=route))
        return dict(s,round=k,route=route)
    def cost(s):
        fees=dict(fixed(q),门票=sum(p['price'] for p in s['route'])*q['people'])
        log('预算管理',fees)
        return dict(s,fees=fees,total=sum(fees.values()))
    def review(s):
        issues=audit(q,s['route'],weather,s['total'])
        if s.get('halt'):issues.append(s['halt'])
        if '时间冲突' in issues:
            for a,b in zip(s['route'],s['route'][1:]):
                if a['day']==b['day'] and ((a['hour']+a['duration'])*60+b['transfer']>b['hour']*60 or b['hour']+b['duration']>b['closing']):blocked.add((a['id'],b['id']))
        advice=''
        if ai and group!='A' and s['round']==1 and (s['raw'] or model is not ask):
            obj=model_call('审核武汉方案。根据违规项给出一条不超过50字的建议，返回 {"advice":"建议","prefer":[建议优先的候选编号]}。',[q,issues,s['fees'],[p['name'] for p in s['route']],{i:p['name'] for i,p in P.items() if not p['price']}])
            if isinstance(obj,dict):
                advice=str(obj.get('advice',''))[:150]
                pref=obj.get('prefer')
                if isinstance(pref,list):
                    s=dict(s,order=list(dict.fromkeys([i for i in pref if type(i)==int and i in P]+s['order'])))
        log('质量审核',dict(issues=issues,advice=advice))
        return dict(s,issues=issues)
    def dispatch(s):
        status='通过' if not s['issues'] else '重试' if group=='C' and s['round']<3 and not s.get('halt') else '未通过'
        reasons={'超支':'限定可用门票余额','必去':'跨日分配必去点','时间':'排除冲突换乘','重复':'全程去重','闭馆':'重选可用日期','排除':'剔除禁选地点','站数':'限制每日站数'}
        actions=[v for k,v in reasons.items() if any(k in x for x in s['issues'])]
        log('调度',dict(status=status,actions=actions if status=='重试' else []))
        return dict(s,status=status)
    g=StateGraph(dict)
    for f in [analyse,retrieve,plan,cost,review,dispatch]:g.add_node(f.__name__,f)
    g.add_edge(START,'analyse')
    g.add_conditional_edges('analyse',lambda s:END if s['status']=='输入无效' else 'retrieve')
    for a,b in zip(['retrieve','plan','cost','review'],['plan','cost','review','dispatch']):g.add_edge(a,b)
    g.add_conditional_edges('dispatch',lambda s:'plan' if s['status']=='重试' else END)
    s=g.compile().invoke({'round':0})
    s.pop('order',None)
    if s.get('route'):
        r=s['route']
        s['metrics']=dict(km=round(sum(p['leg']['km'] for p in r),2),minutes=sum(p['transfer'] for p in r),match=round(sum(p['tag']==q['interest'] for p in r)/len(r),3),required=len(set(q['must'])&{p['name'] for p in r}),balance=q['budget']-s['total'])
    s.update(id=uuid.uuid4().hex,parent=parent,request=q,group=group,trace=trace,weather=weather,warnings=warnings,tokens=sum(usage),calls=len(usage),created=dt.datetime.now().isoformat(timespec='seconds'),online=bool(s.get('raw')))
    if save:
        with closing(sqlite3.connect(db)) as c:
            c.execute('CREATE TABLE IF NOT EXISTS trips(id TEXT PRIMARY KEY,data TEXT)')
            c.execute('INSERT INTO trips VALUES(?,?)',(s['id'],dump(s)))
            c.commit()
    return s
