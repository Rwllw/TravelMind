def pdf(s):
    import pymupdf as fitz
    doc=fitz.open()
    page=doc.new_page(width=595,height=842)
    def line(y,t,size=12):
        page.insert_text((42,y),str(t),fontsize=size,fontname='china-s',color=(0.03,0.27,0.28))
    line(65,'武汉行程  /  '+s['status'],23)
    q=s['request']
    line(103,f"{q['date']} 出发   {q['people']} 人   预算 {q['budget']} 元   预计 {s['total']} 元")
    line(130,'   '.join(f'{k} {v} 元' for k,v in s['fees'].items()))
    for i,p in enumerate(s['route']):
        line(182+45*i,f"第 {p['day']} 天   {p['hour']:02}:00   {p['name']}   {p['price']} 元/人   换乘 {p['transfer']} 分")
    line(670,' / '.join(s['issues']) or '通过课程规则审核')
    line(710,'模拟票价与时段，不含城际交通。请核实预约、天气及开放安排。')
    line(740,s['id'],9)
    return doc.tobytes()
