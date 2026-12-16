import time
import streamlit as st

from rag_core import (
    load_chunks, get_vecs, retrieve, ask_stream,
    rewrite_question, save_upload, title_of, DOC_FILE, MIN_SCORE,
)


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
