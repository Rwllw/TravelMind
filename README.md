# TravelMind 3.0 · 武汉旅游规划系统

主报告为同目录的《TravelMind-3.0-实验报告.docx》。本项目在 Windows 64 位、Python 3.13.0 上验证。请将完整压缩包解压到可写目录，保留子目录结构。

## 启动

1. 安装 64 位 Python 3.13，在安装时启用 Python Launcher 或将 Python 加入 PATH。
2. 双击 start.bat。首次启动通过 pip 下载依赖并创建 .venv3，需要联网。后续复用本机虚拟环境。
3. 浏览器访问终端显示的地址，通常为 http://127.0.0.1:8501 。关闭服务按 Ctrl+C。

如果使用命令行，可在项目目录执行以下命令。

    python -m venv .venv3
    .venv3\Scripts\python.exe -m pip install -r requirements.txt
    .venv3\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1

## 判定与复现

- 默认关闭 DeepSeek 和路网开关。保留“天气不限制”即可用本地规则与 SQLite 生成行程，不需要 API 密钥。底图、天气和道路数据需联网。
- 选择 2027 年 1 月 3 日、两人两天、预算 2,000 元、慢游、自然，必去“东湖听涛景区”和“湖北省博物馆”。在“智能体中心”对比初案与联合排程。预期先去省博，次日游东湖。
- 进入“测试评估”选择在线实验第 1 题 C 组，可查看 1,050 元方案如何调整到 840 元。第 2、8 题的模型原始输出天数不足，降级结果没有计入通过。
- 在项目目录的 PowerShell 运行 **.\start.bat test**。该命令在临时副本中检查 100 项本地测试、30 条分组记录、8 个页面和 PDF 导出。末行出现 PASS 表示验证通过。安装依赖后复测不需要网络，不写入历史库，也不改变提交的实验记录。

## 文件说明

- app.py、planner.py 和 exporter.py 分别提供界面、工作流与 PDF 导出。
- agents/ 包含中文解析和场馆规则。algorithms/ 提供 CP-SAT 联合求解。data/ 存放 60 条教学样本与武汉图片。
- verify.py、ui_check.py、check.py 和 tests/tests.jsonl 为测试脚本与本地运行快照。第 n 条测试对应文件第 n 行。
- benchmark.py 定义 10 道题和可选采集逻辑。experiments/responses.jsonl 留存 30 次历史模型响应，evaluate.py 以统一规则评分，结果见 experiments/online.jsonl。B 与 C 共享模型响应，不重复计费。experiments/tools.json 为页面使用的独立路网查询样本，不计入三组实验。
- 可选联网模式从项目内 .streamlit/secrets.toml 读取 DEEPSEEK_API_KEY。密钥和本机历史库 trips3.db 不随提交包分发。只有主动开启模型或单独运行付费采集才会请求 DeepSeek。复核结果无需重新采集。

## 数据说明

预算、时段和坐标为课程估计，不含城际交通。资料与预约提示见 agents/venues.py。底图与路线基于 OpenStreetMap 数据及 OSRM，天气由 Open-Meteo 提供。封面和首页图片采用 Alancrh 的武汉长江大桥全景缩放预览，原图 https://commons.wikimedia.org/wiki/File:Wuhan_Yangtze_River_Bridge_panorama.jpg ，许可 https://creativecommons.org/licenses/by-sa/3.0/ 。地图数据署名见 https://www.openstreetmap.org/copyright 。

