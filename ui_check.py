from streamlit.testing.v1 import AppTest
import shutil,tempfile,sys
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    for folder in ['agents','algorithms','experiments','data','tests']:
        shutil.copytree(folder,Path(tmp)/folder)
    for f in ['app.py','planner.py','exporter.py']:shutil.copy(f,tmp)
    sys.path.insert(0,tmp)
    a=AppTest.from_file(str(Path(tmp)/'app.py'),default_timeout=35).run()
    assert not a.exception
    a.button[-1].click().run()
    assert not a.exception and a.metric[1].value.endswith('840')
    for i in [0,2,3,4,5,6,7]:
        nav=a.sidebar.radio[0]
        nav.set_value(nav.options[i]).run()
        assert not a.exception,i
        if i==6:
            for name in ['路网实测','本地测试']:
                next(r for r in a.radio if r.label=='证据来源').set_value(name).run()
                assert not a.exception
        if i==3:
            a.button[0].click().run()
            assert not a.exception
        print(i,'ok')
