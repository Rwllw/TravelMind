"""将中文输入中的明确约束合并到草稿。"""
import re
NUM='零〇一二两三四五六七八九十百千万0-9'
def number(s):
    digits=dict(zip('零〇一二两三四五六七八九', '001223456789'))
    s=''.join(digits.get(x,x) for x in s)
    if s.isdigit():return int(s)
    if '万' in s:
        a,b=s.split('万',1)
        return number(a or '1')*10000+(number(b)*(1000 if len(b)==1 else 1) if b else 0)
    total,buf,last=0,'',1
    for c in s:
        if c.isdigit():buf+=c
        else:
            last={'十':10,'百':100,'千':1000}[c]
            total+=int(buf or 1)*last
            buf=''
    return total+int(buf or 0)*(max(1,last//10) if len(buf)==1 else 1)
def merge(text,q,names):
    q=q.copy()
    n='(['+NUM+']+)'
    for k,p in [('budget',r'预算[为是约共到改成降至不超过最多限制在：:\s¥￥]*'+n),('people',n+r'\s*个?人'),('days',n+r'\s*天'),('start',n+'点(?:钟)?(?:出发|开始)')]:
        found=re.findall(p,text)
        if found:q[k]=number(found[-1])
    if '预算' not in text:
        m=re.search(n+'(?:块钱|元)',text)
        if m:q['budget']=number(m[1])
    for k,values in [('interest',['自然','场馆','古迹','美食','街区','购物']),('pace',['均衡','经济','慢游']),('weather',['模拟雨天','实时预报','不限制'])]:
        q[k]=next((v for v in values if v in text),q[k])
    aliases={'东湖':'东湖听涛景区','省博':'湖北省博物馆','湖北省博':'湖北省博物馆','汉口江边':'汉口江滩','江汉路':'江汉路步行街','磨山':'东湖磨山景区','长江大桥':'武汉长江大桥'}
    options={**aliases,**{name:name for name in names}}
    pat='|'.join(map(re.escape,sorted(options,key=len,reverse=True)))
    for part in re.split('[，,。；;！!]',text):
        prev=0
        no=False
        for m in re.finditer(pat,part):
            lead=part[prev:m.start()]
            if re.search('不想去|不想看|不去|排除|不要|不想逛|别去|避开|取消|跳过|不喜欢',lead):no=True
            elif re.search('想去|必去|去|参观|喜欢|加上',lead):no=False
            name=options[m.group()]
            for k,b in [('must',not no),('avoid',no)]:
                q[k]=[v for v in q[k] if v!=name]+([name] if b else [])
            prev=m.end()
    return q
