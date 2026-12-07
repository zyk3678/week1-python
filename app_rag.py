import json                                            # json 数据格式工具箱
import math                                            # math 数学工具箱
import os                                              # os 操作系统工具箱
import time                                            # time 时间工具箱（今天新用：计时）
import requests                                        # requests 上网工具箱
import streamlit as st                                 # streamlit 网页工具箱

from config import API_KEY, BASE_URL, MODEL            # 密钥、网址、模型名

CHAT_URL = BASE_URL + "/chat/completions"              # 聊天接口
EMBED_URL = BASE_URL + "/embeddings"                   # 向量接口
HEADERS = {"Authorization": "Bearer " + API_KEY}       # 信封：出示钥匙

CACHE_FILE = "向量.json"                                # 向量缓存文件
DOC_FILE = "知识库_默认.md"                              # 默认知识库文件（独立于 README）
UPLOAD_FILE = "知识库_上传.md"                            # 上传后存这里
BATCH_SIZE = 10                                         # v4 一次最多 10 段
RECALL_N = 6                                            # 粗筛捞几块
KEEP_N = 2                                              # 精排留几块
MIN_SCORE = 0.40                    # 相似度低于这个值，就认定知识库里没有


def embed(texts):
    """把一批文字变成向量（自动分批，每批最多 10 段）"""
    result = [None] * len(texts)                        # 先造等长空位
    for start in range(0, len(texts), BATCH_SIZE):      # 每批跳 10
        batch = texts[start:start + BATCH_SIZE]         # 切出这一批
        data = {"model": "text-embedding-v4", "input": batch}
        resp = requests.post(EMBED_URL, headers=HEADERS, json=data, timeout=60)
        for it in resp.json()["data"]:
            result[start + it["index"]] = it["embedding"]   # 全局位置 = 起点 + 批内编号
    return result


def cos(a, b):
    """余弦相似度：看两个向量方向有多一致"""
    dot = 0.0                                           # 点积
    na = 0.0                                            # a 的平方和
    nb = 0.0                                            # b 的平方和
    for x, y in zip(a, b):                              # 一一配对
        dot = dot + x * y
        na = na + x * x
        nb = nb + y * y
    if na == 0 or nb == 0:                              # 防止除以 0
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))


def ask(prompt):
    """发一次请求给 AI，返回回答文字"""
    data = {"model": MODEL, "messages": [{"role": "user", "content": prompt}]}
    resp = requests.post(CHAT_URL, headers=HEADERS, json=data, timeout=180)   # 慢的时候要 100 秒以上
    return resp.json()["choices"][0]["message"]["content"]


def ask_stream(prompt):
    """流式版 ask：AI 说一点就交一点出来（用 yield 一小口一小口地吐）"""
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,                                 # 让服务器"边说边发"
    }
    with requests.post(CHAT_URL, headers=HEADERS, json=data,
                       timeout=180, stream=True) as resp:
        for line in resp.iter_lines():                  # 一行一行地收
            if not line:                                # 空行跳过
                continue
            text = line.decode("utf-8")                 # 字节变文字
            if not text.startswith("data: "):           # 只处理 data: 开头的行
                continue
            body = text[6:]                             # 砍掉前面的 "data: "
            if body == "[DONE]":                        # 收到结束标记就停
                break
            d = json.loads(body)                        # 这一行变成字典
            if len(d["choices"]) == 0:                  # 有些心跳包没有内容
                continue
            # 这一小段文字
            delta = d["choices"][0]["delta"]
            if delta.get("reasoning_content"):
                yield "think", delta["reasoning_content"]
            if delta.get("content"):
                yield "text", delta["content"]

def rewrite_question(history, question):
    """把追问改写成能单独检索的完整问题（多轮对话的关键一步）"""
    if len(history) == 0:                       # 第一句话，没有上下文，不用改
        return question

    最近 = history[-4:]                          # 只带最近 4 条（两轮），省 token
    历史文字 = ""
    for m in 最近:                               # m = message（一条消息）
        谁 = "用户" if m["role"] == "user" else "助手"
        历史文字 = 历史文字 + 谁 + "：" + m["content"] + "\n"

    提示词 = (
        "下面是对话历史，以及用户的新问题。\n"
        "新问题可能很短（比如「那 E01 呢」「它要断电吗」），单看不知道在问什么。\n"
        "请把它改写成一句不依赖上下文、能单独用来检索资料的完整问题。\n"
        "只输出改写后的那一句话，不要解释，不要加引号。\n\n"
        "【对话历史】\n" + 历史文字 + "\n"
        "【新问题】\n" + question
    )
    try:
        改后 = ask(提示词).strip()               # strip = 去掉首尾空白
        return 改后 if 改后 != "" else question   # 改空了就退回原问题
    except Exception:                            # 改写失败别让整个提问崩掉
        return question



def save_upload(uploaded):
    """把上传的文件存到硬盘；内容没变就不重写（否则缓存每次都要重算）"""
    text = uploaded.getvalue().decode("utf-8")          # getvalue = 取得值（文件内容）
    if os.path.exists(UPLOAD_FILE):                      # 已经有旧文件？
        with open(UPLOAD_FILE, "r", encoding="utf-8") as f:
            if f.read() == text:                         # 内容一模一样
                return UPLOAD_FILE                       #   直接用，不重写
    with open(UPLOAD_FILE, "w", encoding="utf-8") as f:  # 注意：和上面 if 左对齐
        f.write(text)
    return UPLOAD_FILE


def load_chunks(path=DOC_FILE):
    """读文档 + 切块 + 过滤太短的块，返回文字块列表"""
    with open(path, "r", encoding="utf-8") as f:
        doc = f.read()

    sections = []
    current = ""
    parent = ""                                         # 当前属于哪个二级标题
    for line in doc.split("\n"):
        if line.startswith("## "):                      # 二级标题
            if current.strip() != "":
                sections.append(current)
            parent = line
            current = line + "\n"
        elif line.startswith("### "):                   # 三级标题
            if current.strip() != "":
                sections.append(current)
            current = parent + "\n" + line + "\n"       # 父标题 + 子标题
        else:
            current = current + line + "\n"
    if current.strip() != "":
        sections.append(current)

    clean = []
    for s in sections:
        if len(s.strip()) >= 20:                        # 少于 20 字是空壳，丢掉
            clean.append(s)
    return clean


def get_vecs(sections,path=DOC_FILE):
    """拿向量：能用缓存就用缓存，否则现算并保存"""
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
        count_ok = (cache["count"] == len(sections))
        time_ok = (cache["mtime"] == os.path.getmtime(path))
        if count_ok and time_ok:
            return cache["vecs"], True                  # True = 走了缓存

    vecs = embed(sections)
    cache = {
        "count": len(sections),
        "mtime": os.path.getmtime(path),
        "vecs": vecs,
    }
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    return vecs, False                                  # False = 现算的


def title_of(section):
    """从一块里抠出标题（父标题 + 可能有的子标题）"""
    lines = section.strip().split("\n")
    title = lines[0][:26]                               # 第一行是父标题
    if len(lines) > 1 and lines[1].startswith("### "):
        title = title + " > " + lines[1][:18]           # 拼上子标题
    return title


def retrieve(question, sections, vecs):
    """两段式检索：向量粗筛 + AI 精排，返回 (挑中的块编号, 粗筛前N名, 精排原始回答)"""
    qv = embed([question])[0]                           # 问题变向量（拆箱取唯一一个）

    pairs = []
    for i in range(len(vecs)):
        pairs.append((cos(qv, vecs[i]), i))             # 元组：(分数, 块编号)
    pairs.sort(reverse=True)                            # 从高分到低分
    top = pairs[:RECALL_N]                              # 第一段：粗筛
    if top[0][0] < MIN_SCORE:  # 最高分都太低 → 库里没有
        return [], top, "分数太低，跳过精排"

    candidates = []
    for k in range(len(top)):
        idx = top[k][1]                                 # 第 k 项的块编号
        candidates.append(f"【资料{k + 1}】\n{sections[idx]}")
    candidate_text = "\n\n".join(candidates)

    pick_prompt = f"""下面有 {len(top)} 段资料，编号 1 到 {len(top)}。

{candidate_text}

【问题】
{question}

请只回答与这个问题最相关的 {KEEP_N} 段资料编号，用英文逗号隔开，例如：1,4
只输出编号，不要解释，不要输出别的字。"""

    raw = ask(pick_prompt).replace("，", ",")           # 第二段：AI 精排

    picked = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():                              # 确认是数字
            n = int(part)
            if 1 <= n <= len(top):                      # 编号在范围内
                picked.append(top[n - 1][1])            # 第 n 段 → top 里第 n-1 项
    picked = picked[:KEEP_N]                            # 多的砍掉

    if len(picked) == 0:                                # 兜底：AI 不按格式回
        picked = [top[0][1], top[1][1]]
        return picked, top, "AI 没按格式回，退回向量排序"

    return picked, top, raw.strip()


# ==================== 网页界面从这里开始 ====================
with st.sidebar:
    st.header("⚙️ 知识库设置")
    uploaded=st.file_uploader("换一个知识库（.md / .txt）", type=["md", "txt"])
    if uploaded is not None:                            # 用户传了文件
        当前文件 = save_upload(uploaded)                 # 存到硬盘，拿到路径
    else:                                               # 没传
        当前文件 = DOC_FILE                              # 用默认的
    st.caption(f"当前用的是：{当前文件}")
    st.caption("不传就直接用默认的知识库_默认.md")

    st.divider()                                    # 分隔线
    if st.button("🔄 新对话"):                       # 清空多轮记忆
        st.session_state.对话 = []
        st.rerun()                                  # 马上重跑，让页面反映新状态

st.title("📄 我的项目问答助手")                        # 大标题
st.caption("知识库：知识库_默认.md ｜ 两段式检索（向量粗筛 + AI 精排）")
全部块 = load_chunks(当前文件)                                  # 只读一次文件，后面复用
st.caption(f"知识库共 {len(全部块)} 块资料")              # len = 长度（数几块）

# ---- 抽屉：跨次保留的历史记录 ----
if "history" not in st.session_state:                   # 第一次打开，抽屉里还没这个格子
    st.session_state.history = []                       # 放一个空列表进去

if "对话" not in st.session_state:                       # 多轮对话的记忆
    st.session_state.对话 = []

question = st.text_input(                               # 输入框
    "你想问什么？",                                      # 输入框上方的标签
    placeholder="例如：怎么让程序跑起来",                  # 空白时的提示文字
)

if st.button("提问"):                                   # 按钮：点了才往下走
    if question.strip() == "":                          # 没输入就提示
        st.warning("请先输入一个问题")
    else:
        t0 = time.time()                                # 开始计时（单位：秒）
        try:                                            # 检索阶段：网络/接口可能出错
            with st.spinner("正在检索资料..."):           # 没有字可显示，只能转圈
                sections = 全部块                        # 复用上面读好的块
                vecs, from_cache = get_vecs(sections,当前文件)   # 2. 拿向量
                检索问题 = rewrite_question(st.session_state.对话, question)
                picked, top, pick_info = retrieve(检索问题, sections, vecs)  # 3. 检索

                if len(picked) == 0:                     # 库里没有相关资料
                    st.warning(f"知识库里没有这个问题的资料（最高相似度 {top[0][0]:.2f}，低于阈值 {MIN_SCORE}）。换个问法，或者上传对应的文档。")
                    st.stop()                            # 不调 AI，省时间省钱

                chunks = []
                for 序号, i in enumerate(picked, start=1):  # 序号从 1 开始
                    chunks.append(f"[{序号}] " + sections[i])
                context = "\n\n".join(chunks)  # 4. 拼资料

                # 把最近两轮对话拼成一段文字（给 AI 看，只用来理解指代）
                最近对话 = st.session_state.对话[-4:]
                历史段 = ""
                for m in 最近对话:
                    谁 = "用户" if m["role"] == "user" else "助手"
                    历史段 = 历史段 + 谁 + "：" + m["content"] + "\n"

                answer_prompt = f"""请只根据【资料】回答问题。资料里没有的，就说"资料里没提到"，不要自己编。
【对话历史】只用来理解"它""那"指的是什么，**不能当依据**；答案必须来自【资料】。

【资料】
{context}

【对话历史】
{历史段}

【标注要求】答案里每条信息后面用方括号标出它来自第几块，例如"先断电等 5 分钟[1]"。只能标 [1] 到 [{len(picked)}] 之间的编号。

【问题】
{question}"""
        except Exception as e:                          # 网络断了、接口报错
            st.error(f"检索失败：{e}")                    # error = 红色错误提示
            st.stop()                                   # stop = 停在这里，不再往下走

        st.markdown(f"### 🙋 {question}")                # 问题先显示
        思考坑 = st.empty()                               # 占位符：思考区

        答案坑 = st.empty()                               # 占位符：回答区
        思考 = ""                                         # 攒思考文字
        answer_text = ""                                  # 攒回答文字

        try:                                            # 回答阶段：同样可能中途断
            for kind, piece in ask_stream(answer_prompt):   # 一口一口收
                if kind == "think":                     # 这口是"想"
                    思考 = 思考 + piece
                    思考坑.caption("🤔 " + 思考[-160:])  # 只留最后 160 字
                elif kind == "text":                    # 这口是"答"
                    answer_text = answer_text + piece
                    答案坑.markdown(answer_text)
        except Exception as e:
            st.error(f"回答中途出错：{e}（已显示的部分保留）")

        思考坑.empty()                                    # 答完了，擦掉思考区
        # 在答案下方列出每块资料的编号和标题（出处）
        出处 = ""
        for 序号, i in enumerate(picked, start=1):
            出处 = 出处 + f"[{序号}] " + title_of(sections[i]).lstrip("# ") + "\n"
        答案坑.markdown(answer_text + "\n\n---\n**📎 依据：**\n" + 出处)

        if answer_text.strip() == "":                   # 兜底：一个字都没回来
            answer_text = "（这次没有生成回答，请重试）"

        sec = time.time() - t0                          # 结束计时：两次时间相减

        record = {                                      # 把这一次问答打包成一个字典
            "q": question,                              # 问题
            "a": answer_text,                           # 回答
            "sec": sec,                                 # 用时（秒）
            "picked": picked,                           # 挑中的块编号
            "sections": sections,                       # 全部块（后面显示标题要用）
            "top": top,                                 # 粗筛分数
            "pick_info": pick_info,                     # AI 精排原始回答
            "from_cache": from_cache,                   # 这次向量是否来自缓存
            "n_chunks": len(sections),                  # 一共多少块
        }
        # 把这一轮存进对话记忆（助手的话截断 200 字，省 token）
        st.session_state.对话.append({"role": "user", "content": question})
        st.session_state.对话.append({"role": "assistant", "content": answer_text[:200]})
        st.session_state.history.insert(0, record)      # 插到最前面（最新的在最上面）
        st.rerun()                                      # 立刻重跑一次：让下面的历史区统一画出来

if st.button("清空历史"):                               # 第二个按钮
    st.session_state.history = []                       # 把抽屉清空

st.divider()                                            # 一条横线

# ---- 渲染历史（不管点没点按钮，每次重跑都把抽屉里的东西画出来）----
if len(st.session_state.history) == 0:
    st.info("输入问题，点「提问」。")
else:
    st.caption(f"已问 {len(st.session_state.history)} 个问题（最新的在最上面）")
    for item in st.session_state.history:               # 一条一条画出来
        st.markdown(f"### 🙋 {item['q']}")               # 问题当小标题
        st.markdown(item["a"])                          # 回答
        出处 = ""  # 拼出处那一行
        for 序号, i in enumerate(item["picked"], start=1):
            出处 = 出处 + f"[{序号}] " + title_of(item["sections"][i]).lstrip("# ") + "  "
        st.caption("📎 依据：" + 出处)  # caption = 灰色小字

        if item["from_cache"]:
            cache_text = "向量来自缓存（0 token）"
        else:
            cache_text = "向量重新算过"
        st.caption(
            f"⏱ 用时 {item['sec']:.1f} 秒 ｜ {item['n_chunks']} 块资料 ｜ {cache_text}"
        )

        with st.expander("看看 AI 用了哪几块资料"):        # 折叠区
            st.write(f"AI 精排结果：{item['pick_info']}")
            for i in item["picked"]:
                st.markdown(f"**{title_of(item['sections'][i])}**")
                st.text(item["sections"][i][:300])      # 只显示前 300 字，免得刷屏

            st.divider()                                # 分隔线
            st.write(f"粗筛前 {len(item['top'])} 名的分数（供你对照）：")
            for score, idx in item["top"]:
                st.text(f"{score:.4f}  {title_of(item['sections'][idx])}")

        st.divider()                                    # 每个问答之间也画条线
