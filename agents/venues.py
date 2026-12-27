"""分地点维护来源与教学时段。开放规则需要出发前复核。"""
NOTES={
1:('黄鹤楼日场门票参考 2026 年政府定价清单。临时闭园请查看公告。','https://fgw.wuhan.gov.cn/zfxxgk/zfxxgk_4/sysf/202604/P020260518549310243435.pdf'),
3:('省博请实名预约。周末延时开放及节假日例外以新公告为准。','https://english.wuhan.gov.cn/H_1/NWP/202609/t20260905_2843797.shtml'),
21:('汉口馆曾临时闭馆，出发前请核实展期。','https://www.wuhan.gov.cn/zwgk/tzgg/202608/t20260829_2840574.shtml'),
28:('科技馆预约与开馆安排会变化，请核对当期公告。','https://www.wuhan.gov.cn/zwgk/tzgg/202407/t20240711_2427033.shtml'),
29:('请核对江汉关博物馆具体馆址与开放安排。','https://wlj.wuhan.gov.cn/zfxxgk/fdzdgknr/jgjj/zsdw/202008/t20200827_1437247.shtml'),
31:('武汉博物馆位于江汉区青年路，出发前核对开放日。','https://wlj.wuhan.gov.cn/zfxxgk/fdzdgknr/jgjj/zsdw/202008/t20200827_1437246.shtml'),
47:('琴台馆曾临时闭馆，出发前请核查展期。','https://www.wuhan.gov.cn/zwgk/tzgg/202608/t20260829_2840574.shtml'),
56:('马鞍山森林公园票价参照 2026 年政府定价清单。','https://fgw.wuhan.gov.cn/zfxxgk/zfxxgk_4/sysf/202604/P020260518549310243435.pdf')}
def enrich(p):
    i=p['id']
    museum=p['tag']=='场馆'
    note,url=NOTES.get(i,('请核实入校政策' if p['tag']=='校园' else '开放和预约待核实',''))
    return dict(p,opening=9 if museum else 8,closing=17 if museum else 19,duration=3 if i in (3,50,51,54) else 1 if p['tag'] in ['美食','街区'] else 2,closed=[0,1] if i==28 else [0] if museum else [],note=note,source=url)
def slot(p,q,second=False):
    return max(p['opening'],q['start'],14 if second else 0)
def possible(a,b,q,minutes):
    h=slot(a,q)
    j=max(slot(b,q,True),h+a['duration']+(minutes+59)//60)
    return j+b['duration']<=b['closing']
