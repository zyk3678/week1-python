import json                                               # json 数据格式工具箱
import requests                                           # requests 上网工具箱
from config import API_KEY, BASE_URL, MODEL               # 密钥、网址、模型名

URL = BASE_URL + "/chat/completions"                      # 聊天接口地址
HEADERS = {"Authorization": "Bearer " + API_KEY}          # 信封：出示钥匙


def ask(prompt):
    """发一次请求给 AI，返回它的回答文字"""
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }
    resp = requests.post(URL, headers=HEADERS, json=data, timeout=60)
    return resp.json()["choices"][0]["message"]["content"]   # 拆信封取回答


# ================= 第 1 步：读知识库 =================
with open("README.md", "r", encoding="utf-8") as f:       # r 读模式
    doc = f.read()                                        # doc = document 文档


# ================= 第 2 步：按标题切块 =================
sections = []                                             # section 章节、块
current = ""                                              # 当前正在攒的这一块

for line in doc.split("\n"):                              # 一行一行看
    if line.startswith("## ") and current != "":          # 遇到新标题，且手上已有内容
        sections.append(current)                          # 把攒好的这一块存起来
        current = line + "\n"                             # 再开一个新块
    else:
        current = current + line + "\n"                   # 否则继续往当前块里加

if current.strip() != "":                                 # 循环结束后补最后一块
    sections.append(current)

print(f"知识库切成了 {len(sections)} 块")


# ================= 第 3 步：让 AI 提关键词 =================
def get_keywords(question):
    """让 AI 从问题里提取检索用的关键词（含同义词）"""
    prompt = f"""请从下面的问题里提取 3 个用于文档检索的关键词。
只输出 JSON 数组，不要解释，不要用 ``` 包裹。
格式：["关键词1","关键词2","关键词3"]
必须包含同义词：如果问题说"启动"，就要给出"运行"。

问题：{question}"""

    raw = ask(prompt)                                     # raw 原始的（AI 返回的文字）
    raw = raw.replace("```json", "").replace("```", "").strip()   # 防 AI 不听话，把包裹符号擦掉
    return json.loads(raw)                                # 文字 → 真正的列表


# ================= 第 4 步：检索 =================
def search(keywords, sections, top=2):
    """在所有块里找命中关键词的，最多返回 top 块"""
    hits = []                                             # hit 命中
    for s in sections:                                    # 每一块都检查
        for kw in keywords:                               # 每个关键词都试一遍
            if kw in s:
                hits.append(s)
                break                                     # 这块已经命中，别再重复加进去
    return hits[:top]                                     # 切片：只要前 top 块


# ================= 主流程 =================
question = input("输入你的问题：")

print("AI 正在提取关键词...")
kws = get_keywords(question)                              # kws = keywords 关键词
print("提取到：", kws)

hits = search(kws, sections)
print(f"命中 {len(hits)} 块")
for h in hits:
    print("   →", h.strip().split("\n")[0][:30])           # 打印每块的标题行

if len(hits) == 0:
    print("没找到相关资料")
else:
    context = "\n\n".join(hits)                           # context 上下文资料

    prompt = f"""请只根据下面的资料回答问题。资料里没有的，就说"资料里没提到"，不要自己编。

【资料】
{context}

【问题】
{question}"""

    print()
    print("【AI 回答】")
    print(ask(prompt))