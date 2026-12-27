import streamlit as st
import pandas as pd
import pydeck as dk
from planner import *
from exporter import pdf
st.set_page_config(page_title='智游武汉 · TravelMind',layout='wide',page_icon='⛵')
st.markdown("""<style>
.stApp{background:#f6f8f6;color:#163a3d}
section[data-testid="stSidebar"]{background:#e8efec}
.hero{background:linear-gradient(116deg,#073d48,#097669);padding:32px;border-radius:16px;color:white;margin-bottom:22px}
.hero strong{display:block;font-size:32px;margin:10px 0}
div[data-testid="stMetric"]{background:white;border-radius:14px;padding:16px}
</style>""",unsafe_allow_html=True)
S=st.session_state
P=catalog()
names=[p['name'] for p in P.values()]
references={
    '黄鹤楼':('武汉市发改委 2026 年景区价格清单 · 门票 70 元','https://fgw.wuhan.gov.cn/zfxxgk/zfxxgk_4/sysf/202604/P020260518549310243435.pdf'),
    '湖北省博物馆':('武汉市政府 2025 年公告 · 实名预约，节假日需查新公告','https://3g.wuhan.gov.cn/hdjl/rdhy/202501/t20250116_2519092.shtml')}
if 'draft' not in S:S.draft=dict(default(),interest='古迹')
def hero(title,sub):
    st.markdown(f'<div class="hero">TRAVELMIND　 /　 WUHAN　 03<strong>{title}</strong>{sub}</div>',unsafe_allow_html=True)
pages=['城市首页','智能规划','每日行程','预算对比','天气中心','智能体中心','测试评估','历史回放']
with st.sidebar:
    st.title('智游武汉 · 3.0')
    page=st.radio('旅行工作台',pages,index=1)
    st.divider()
    ai=st.toggle('DeepSeek 协作')
    roads=st.toggle('OSRM 道路查询')
    st.caption('模型开启后发送描述、选项与景点，按量计费。路网查询发送景点坐标。实时预报使用武汉市中心位置。')
    st.caption('课程原型 · 费用、坐标、周一闭馆与游玩时段为教学样本。请核实真实开放及预约信息。')
def replay(s):
    st.write('任务编号',s['id'])
    st.caption('按顺序选择任一步，查看当时的输入和结果；耗时按相邻记录计算。')
    step=st.slider('回放步骤',1,max(2,len(s['trace'])),1,key='step'+s['id'])
    e=s['trace'][min(step,len(s['trace']))-1]
    st.progress(min(1.0,step/len(s['trace'])),text=e['node'])
    st.json(dump(e['data']),expanded=False)
    if s.get('parent'):st.caption('上一版 '+s['parent'])
    st.write(f"工作流模型成功响应 {s['calls']} 次 · {s['tokens']} tokens · 共 {s['trace'][-1]['ms']} ms")
    for i,e in enumerate(s['trace']):
        with st.expander(f"{i+1:02}　{e['node']}　本步 {e['ms']-(s['trace'][i-1]['ms'] if i else 0)} ms"):
            st.json(dump(e['data']))
    st.download_button('下载运行快照',dump(s).encode(),'wuhan.json','application/json')
def display(s):
    if s['status']=='输入无效':st.error('输入无效');return
    a,b,c=st.columns(3)
    a.metric('全员预算',f"¥ {s['request']['budget']}")
    b.metric('预计支出',f"¥ {s['total']}")
    c.metric('剩余金额',f"¥ {s['request']['budget']-s['total']}")
    if s.get('metrics'):
        m=s['metrics']
        st.caption(f"日内路段合计 {m['km']} km　换乘 {m['minutes']} 分钟　偏好命中 {m['match']:.0%}　必去覆盖 {m['required']}/{len(s['request']['must'])}")
    if s['issues']:st.error('未通过，仅供诊断 · '+'、'.join(s['issues']))
    else:st.success(f"第 {s['round']} 轮审核通过 · "+('DeepSeek 方案参与' if s['online'] else '规则规划'))
    for m in set(s['warnings']):st.warning(m)
    layers=[]
    for day,w in enumerate(s['weather'],1):
        pts=[p for p in s['route'] if p['day']==day]
        with st.container(border=True):
            st.subheader(f"第 {day} 天　{w['date']}")
            for i,p in enumerate(pts):
                if i:
                    leg=p['leg']
                    st.caption(f"↓ {leg['source']} · {leg['km']} km · 约 {p['transfer']} 分钟")
                    path=leg['path'] or [[x['lon'],x['lat']] for x in pts]
                    layers.append(dk.Layer('PathLayer',[{'path':path}],get_path='path',get_color=[[18,114,98],[233,119,66],[50,105,211],[116,66,141],[85,130,56]][day-1],width_min_pixels=4))
                st.write(f"**{p['hour']:02}:00 – {p['hour']+p.get('duration',2):02}:00　{p['name']}**　 {p['area']} · {p['tag']} · ¥{p['price']}/人")
                if p.get('note'):st.caption(p['note'])
                if p.get('source'):st.markdown('[核对来源]('+p['source']+')')
                elif p['name'] in references:
                    label,url=references[p['name']]
                    st.caption(f'[{label}]({url})')
    if s['route']:
        layers.append(dk.Layer('ScatterplotLayer',s['route'],get_position='[lon,lat]',get_fill_color=[12,77,75],get_radius=100,radius_min_pixels=6,pickable=True))
        st.pydeck_chart(dk.Deck(layers=layers,map_style='light',initial_view_state=dk.ViewState(latitude=30.56,longitude=114.32,zoom=10),tooltip={'text':'第 {day} 天 · {name}'}))
        st.caption('示意坐标 · 底图需联网 · OSRM / OpenStreetMap contributors · 直线估计不代表实际道路')
    st.download_button('导出中文 PDF',pdf(s),'Wuhan.pdf','application/pdf')
def readfile(name):
    return [json.loads(x) for x in (ROOT/name).read_text(encoding='utf8').splitlines()]
if page==pages[0]:
    hero('从江城出发，安排你的武汉假期','60 个候选地点　 /　 6 个协作节点　 /　 最多 3 轮审核')
    st.image(str(ROOT/'data'/'bridge.png'),width='stretch')
    st.caption('[武汉长江大桥全景 · Alancrh](https://commons.wikimedia.org/wiki/File:Wuhan_Yangtze_River_Bridge_panorama.jpg) · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) · 网页预览版')
    for col,(title,spots) in zip(st.columns(3),[('武昌寻古',['黄鹤楼','昙华林']),('东湖漫步',['东湖听涛景区','湖北省博物馆']),('汉口街巷',['江汉路步行街','黎黄陂路'])]):
        with col:
            st.subheader(title)
            st.write(' → '.join(spots))
            if st.button('选用'+title):
                S.draft=dict(default(),must=spots,budget=1800)
                st.success('已载入智能规划，请在左侧打开。')
    st.subheader('地点资料与预约提示')
    st.dataframe(pd.DataFrame(P.values()).drop(columns=['source'],errors='ignore').rename(columns={'name':'地点','area':'片区','tag':'类别','price':'模拟票价','opening':'起始','closing':'结束','duration':'小时','note':'核验提示'}),hide_index=True)
elif page==pages[1]:
    hero('这趟武汉，你想怎么玩？','输入想法后解析，检查表单再生成。可在上一版基础上继续修改。')
    text=st.text_input('旅行想法','',placeholder='两人三天，预算 1500 元，想去黄鹤楼和昙华林')
    if st.button('解析并更新表单',disabled=not text):
        try:
            S.draft,t=parse(text,S.draft,ai,P)
            st.success(f'请检查下方选项，未识别的内容需手动补充。解析消耗 {t} tokens')
        except Exception as e:st.warning('解析失败，请检查配置或手动选择。'+type(e).__name__)
    q=S.draft.copy()
    q.setdefault('level','标准')
    st.caption('东湖默认对应听涛景区。请核对必去、排除和预算。切换页面前请生成以保存表单。')
    def select(label,key,opts):return st.selectbox(label,opts,index=opts.index(q[key]))
    with st.form('plan'+str(hash(dump(q)))):
        a,b,c=st.columns(3)
        with a:
            q['date']=str(st.date_input('武汉出发日期',dt.date.fromisoformat(q['date'])))
            q['days']=st.number_input('天数',1,5,q['days'])
            q['start']=st.slider('最早出发时间',8,11,q['start'])
        with b:
            q['people']=st.number_input('同行人数',1,10,q['people'])
            q['budget']=st.number_input('全员预算（元）',0,100000,q['budget'])
            q['interest']=select('优先体验','interest',['自然','场馆','古迹','美食','街区','购物'])
        with c:
            q['pace']=select('节奏','pace',['均衡','经济','慢游'])
            q['weather']=select('天气策略','weather',['不限制','模拟雨天','实时预报'])
            q['must']=st.multiselect('必去',names,q['must'])
        q['level']=select('消费标准','level',['经济','标准','品质'])
        q['avoid']=st.multiselect('排除',names,q['avoid'])
        go=st.form_submit_button('生成行程',type='primary')
    if go:
        if set(q['must']) & set(q['avoid']):
            st.error('同一景点不能既必去又排除。请修正后重试。')
            st.stop()
        S.draft=q
        with st.status('六节点协作中',expanded=True) as progress:
            S.trip=run(q,ai,roads=roads,parent=S.get('trip',{}).get('id',''),notify=lambda e:st.write('✓',e['node'],str(e['ms'])+' ms'))
            S.pop('variants',None)
            progress.update(label='计算完成',state='complete',expanded=False)
    if 'trip' in S:
        st.caption('以下为最近生成的方案，修改表单后请重新生成。')
        display(S.trip)
elif page==pages[6]:
    hero('测试与评估','离线断言与在线实验分开统计，降级结果不计入模型通过。')
    rows=readfile('tests/tests.jsonl')
    st.metric('回归测试通过',f"{sum(r['passed'] for r in rows)} / {len(rows)}")
    logs=readfile('experiments/online.jsonl')
    st.bar_chart(pd.DataFrame([dict(方案=g,通过=sum(r['passed'] for r in logs if r['group']==g)) for g in 'ABC']).set_index('方案'))
    st.caption('A 直接生成，B 协作首轮，C 含反馈修复。B 与 C 共用同一次生成。10 题中 2 题预期拒绝。回放耗时不含模型网络时间。')
    st.dataframe([dict(题号=r['case'],组=r['group'],预期=r['expected'],判定='符合' if r['passed'] else '模型无效' if r['fallback'] else '不符合',费用=r['total'],轮次=r['round'],模型毫秒=r['model_ms'],tokens=r['tokens']) for r in logs],hide_index=True)
    kind=st.radio('证据来源',['在线实验','本地测试','路网实测'],horizontal=True)
    if kind=='本地测试':
        i=st.selectbox('查看断言记录',range(len(rows)),format_func=lambda i:rows[i]['test'])
        replay(rows[i]['run'])
    elif kind=='在线实验':
        i=st.selectbox('查看实验任务',range(len(logs)),format_func=lambda i:f"题 {logs[i]['case']} · {logs[i]['group']}")
        st.caption('原始响应和审核结果。回放不会再次计费。')
        st.json([x for x in readfile('experiments/responses.jsonl') if x['case']==logs[i]['case'] and (x['stage']=='A')==(logs[i]['group']=='A')],expanded=False)
        replay(logs[i])
        if not logs[i]['online']:st.warning('模型输出无效。降级接管不计模型成功。')
    else:
        sample=json.loads((ROOT/'experiments'/'tools.json').read_text(encoding='utf8'))['run']
        display(sample)
        replay(sample)
elif page==pages[7]:
    records=history()
    if not records:st.info('请先生成行程。');st.stop()
    i=st.selectbox('最近 50 条记录',range(len(records)),format_func=lambda i:records[i]['created']+' '+records[i]['status']+' '+records[i]['id'][:6])
    s=records[i]
    if st.button('恢复到规划页'):
        if s['status']!='输入无效':
            S.trip=s
            S.draft=s['request']
            S.pop('variants',None)
            st.success('已恢复，打开智能规划继续修改。')
    replay(s)
    display(s)
else:
    if 'trip' not in S or S.trip['status']=='输入无效':st.info('请先在智能规划生成有效任务。');st.stop()
    s=S.trip
    st.title(page)
    if page==pages[2]:display(s)
    if page==pages[3]:
        st.bar_chart(pd.DataFrame({'费用':s['fees']}))
        st.caption('每间每晚住宿、每人每日餐饮、每人每日交通（元） · 经济 120/50/15，标准 180/60/20，品质 350/100/40。均不含城际交通。')
        st.write('当前标准',s['request'].get('level','标准'))
        st.table([{'标准':level,**fixed(dict(s['request'],level=level)),'门票余量':s['request']['budget']-sum(fixed(dict(s['request'],level=level)).values())} for level in ['经济','标准','品质']])
        if st.button('比较三种节奏（本地规则）'):
            S.variants=[run(dict(s['request'],pace=p),parent=s['id'],forecast_fn=lambda:{w['date']:(w['prob'],w['temp']) for w in s['weather']}) for p in ['经济','均衡','慢游']]
        for v in S.get('variants',[]):
            st.write(v['request']['pace'],v['status'],f"¥{v['total']}",' / '.join(p['name'] for p in v['route']))
    if page==pages[4]:
        st.write('策略',s['request']['weather'])
        st.table([{'日期':w['date'],'最高温 °C':w['temp'],'降水概率 %':w['prob'],'安排':'室内' if w['rain'] else '不限'} for w in s['weather']])
        st.caption('Open-Meteo · 概率达到 60% 时只排场馆。空值表示未查询或预报不可用。')
        for msg in s['warnings']:st.warning(msg)
    if page==pages[5]:replay(s)
