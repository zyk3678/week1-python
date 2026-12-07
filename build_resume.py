# 生成简历 Word 文档（一页纸）
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

文档 = Document()

# 个人信息存在独立文件里（该文件已 gitignore，手机号邮箱不会上传 GitHub）
try:
    from 简历_个人信息 import 个人信息
except ImportError:
    个人信息 = {"姓名": "【姓名】", "手机": "【手机】", "邮箱": "【邮箱】",
            "城市": "【城市】", "学校": "【学校全称】"}

# 页面：A4，窄边距
节 = 文档.sections[0]
节.top_margin = Cm(1.2)
节.bottom_margin = Cm(1.2)
节.left_margin = Cm(1.6)
节.right_margin = Cm(1.6)

# 正文默认字体（中文必须单独设 eastAsia，否则中文会 fallback 成宋体）
样式 = 文档.styles["Normal"]
样式.font.name = "微软雅黑"
样式.font.size = Pt(9)
样式.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
样式.paragraph_format.space_after = Pt(1.2)
样式.paragraph_format.line_spacing = 1.05


def 段(文字="", 粗体=False, 字号=None, 颜色=None, 段前=0, 段后=1.5, 对齐=None):
    """加一个普通段落，返回它，方便再往里加 run"""
    p = 文档.add_paragraph()
    p.paragraph_format.space_before = Pt(段前)
    p.paragraph_format.space_after = Pt(段后)
    if 对齐 is not None:
        p.alignment = 对齐
    if 文字:
        r = p.add_run(文字)
        r.bold = 粗体
        if 字号:
            r.font.size = Pt(字号)
        if 颜色:
            r.font.color.rgb = 颜色
    return p


def 小节标题(文字):
    """一、二、三 这种小节标题：加粗 + 上下留白"""
    p = 段(文字, 粗体=True, 字号=11, 段前=5, 段后=2)
    # 标题下面加一条细横线（用段落边框模拟）
    return p


def 圆点(文字, 粗体前缀=None):
    """带 · 的条目；粗体前缀用于「做了什么：」这种引导词"""
    p = 文档.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.left_indent = Cm(0.42)
    p.paragraph_format.first_line_indent = Cm(-0.42)
    p.add_run("· ")
    if 粗体前缀:
        r2 = p.add_run(粗体前缀)
        r2.bold = True
    p.add_run(文字)
    return p


# ===== 头部 =====
段(个人信息["姓名"], 粗体=True, 字号=20, 段后=1)
段("求职意向：Python / AI 应用开发（实习）　｜　到岗时间：2027 年 6 月（可提前实习）",
  粗体=True, 字号=10, 段后=2)
段(f"手机：{个人信息['手机']}　｜　邮箱：{个人信息['邮箱']}　｜　现居：{个人信息['城市']}"
   "　｜　GitHub：github.com/zyk3678/week1-python",
  字号=9, 段后=3)

# ===== 一、专业技能 =====
小节标题("一、专业技能")
圆点("变量 / 条件 / 循环 / 函数 / 列表字典 / 文件读写 / 异常处理 / JSON，可独立完成 300 行以上多函数程序",
  粗体前缀="Python：")
圆点("调用阿里云百炼（通义千问）API；流式输出（SSE）解析；约束模型只输出 JSON；提示词按资料 / 历史 / 问题分区",
  粗体前缀="大模型应用：")
圆点("分块、向量化（text-embedding-v4，1024 维）、余弦粗筛 + 大模型精排、向量缓存、追问改写、拒答阈值、出处标注",
  粗体前缀="RAG 检索增强：")
圆点("表单、指标卡、图表、文件上传、会话状态（st.session_state））", 粗体前缀="Web 界面：Streamlit（")
圆点("Git（commit / push / tag）、PyCharm、Markdown、命令行　｜　在学：SQL、FastAPI", 粗体前缀="工具：")

# ===== 二、项目经历 =====
小节标题("二、项目经历")

段("文档问答助手（RAG）　｜　Python + Streamlit + 阿里云百炼　｜　2026.12", 粗体=True, 字号=10, 段前=2)
圆点("把 Markdown 知识库（8 块）做成可问答的网页助手，支持上传替换知识库。", 粗体前缀="做了什么：")
圆点("向量粗筛 6 块 → 大模型只回编号精排 2 块，解决向量分不清「E02 / E03」编号差异的问题。",
  粗体前缀="两段式检索：")
圆点("答案逐字输出、首字 3 秒内出现；思考过程单独显示成灰字，避免长时间干等。",
  粗体前缀="流式输出：")
圆点("检索前先把「那 E01 呢」改写成「E01 报警怎么处理」，追问检索分从 0.43 提到 0.63。",
  粗体前缀="多轮追问：")
圆点("知识块编号，答案每句标 [1][2]，下方列出编号与标题对照，可对着原文核对。",
  粗体前缀="答案带出处：")
圆点("实测相关问题相似度 0.60–0.66、无关问题 0.16–0.30，阈值取 0.4；无关问题 2 秒内拒答且不调用模型。",
  粗体前缀="拒答阈值：")
圆点("关键问题命中排名第 6 → 第 3，相似度 0.54 → 0.62，回答从「通用」变为「断电 5 分钟、地线 4 欧姆」级具体。",
  粗体前缀="效果：")

段("记账本网页版　｜　Python + Streamlit　｜　2026.11", 粗体=True, 字号=10, 段前=3)
圆点("把命令行记账本改造成网页版，含分类占比图表、月度报告生成（Markdown）与 AI 消费分析；用 cpolar 内网穿透做公网演示，面试可现场打开。")

段("命令行记账工具　｜　Python　｜　2026.11", 粗体=True, 字号=10, 段前=2.5)
圆点("8 项功能（记账 / 查询 / 统计 / 删除 / 预算提醒 / 一句话记账 / AI 分析 / 生成报告），数据存 JSON，12 个函数拆分。")
圆点("用自然语言记账：「打车花了 28 块」→ 金额 28、类别「交通」；类别走白名单校验，AI 输出用 JSON 约束并做异常兜底。")

# ===== 三、教育背景与证书 =====
小节标题("三、教育背景与证书")
圆点(f"{个人信息['学校']}　｜　工业机器人技术　｜　大专　｜　2024.09 – 2027.06")
圆点("低压电工作业证（特种作业操作证，应急管理部颁发）　｜　有效期 6 年，每 3 年复审")

# ===== 四、自我评价 =====
小节标题("四、自我评价")
圆点("从 2026 年 11 月起每天动手写代码、连续 50 天以上，独立完成 3 个可运行项目，全部开源在 GitHub（含提交记录与 tag 版本）。")
圆点("习惯用数据定位问题：效果不好先打印分数、看排名，再改参数，不靠感觉调。")
圆点("工业机器人专业背景，熟悉报警代码、PLC、伺服、传感器等现场术语；持低压电工证，可自行低压接线与开柜检查。")

文档.save("简历.docx")
print("已生成 简历.docx")