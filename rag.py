import json                                             # json 数据格式工具箱
import math                                             # math 数学工具箱
import os                                               # os 操作系统工具箱
import requests                                         # requests 上网工具箱
from config import API_KEY, BASE_URL, MODEL             # 密钥、网址、模型名

CHAT_URL = BASE_URL + "/chat/completions"               # 聊天接口
EMBED_URL = BASE_URL + "/embeddings"                    # 向量接口
HEADERS = {"Authorization": "Bearer " + API_KEY}        # 信封：出示钥匙

CACHE_FILE = "向量.json"                                 # 缓存文件名
DOC_FILE = "README.md"                                   # 知识库文件
BATCH_SIZE = 10                                          # 阿里云 v4 一次最多 10 段


def embed(texts):
    """把一批文字变成向量（自动分批，每批最多 10 段）"""
    result = [None] * len(texts)                          # 先造等长的空位
    for start in range(0, len(texts), BATCH_SIZE):         # 每批跳 10
        batch = texts[start:start + BATCH_SIZE]            # 切出这一批
        data = {"model": "text-embedding-v4", "input": batch}
        resp = requests.post(EMBED_URL, headers=HEADERS, json=data, timeout=60)
        items = resp.json()["data"]
        for it in items:
            result[start + it["index"]] = it["embedding"]   # 全局位置 = 起点 + 批内编号
    return result


def cos(a, b):
    """余弦相似度：看两个向量方向有多一致"""
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot = dot + x * y
        na = na + x * x
        nb = nb + y * y
    if na == 0 or nb == 0:                                # 防止除以 0
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))


def ask(prompt):
    """发一次请求给 AI，返回回答文字"""
    data = {"model": MODEL, "messages": [{"role": "user", "content": prompt}]}
    resp = requests.post(CHAT_URL, headers=HEADERS, json=data, timeout=60)
    return resp.json()["choices"][0]["message"]["content"]


# ================= 第 1 步：读文档 + 切块（细到 ###）=================
with open(DOC_FILE, "r", encoding="utf-8") as f:
    doc = f.read()

sections = []
current = ""
parent = ""                                              # 当前属于哪个二级标题

for line in doc.split("\n"):
    if line.startswith("## "):                           # 二级标题
        if current.strip() != "":
            sections.append(current)                     # 收旧块
        parent = line                                    # 记住父标题
        current = line + "\n"                            # 开新块
    elif line.startswith("### "):                        # 三级标题
        if current.strip() != "":
            sections.append(current)                     # 收旧块
        current = parent + "\n" + line + "\n"             # 父标题 + 子标题
    else:                                                # 普通行
        current = current + line + "\n"
if current.strip() != "":
    sections.append(current)                             # 收最后一块

clean = []                                               # 过滤太短的块
for s in sections:
    if len(s.strip()) >= 20:
        clean.append(s)
sections = clean

print(f"切了 {len(sections)} 块")


# ================= 第 2 步：算向量（有缓存就用缓存）=================
vecs = None
if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        cache = json.load(f)
    count_ok = (cache["count"] == len(sections))
    time_ok = (cache["mtime"] == os.path.getmtime(DOC_FILE))
    if count_ok and time_ok:
        vecs = cache["vecs"]
        print("从缓存读取向量，0 token")
    else:
        print("块数或文档变过了，缓存作废，重新计算")

if vecs is None:
    print("正在算向量...")
    vecs = embed(sections)
    cache = {
        "count": len(sections),
        "mtime": os.path.getmtime(DOC_FILE),
        "vecs": vecs,
    }
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    print("已保存到", CACHE_FILE)


# ================= 第 3 步：检索 =================
question = input("输入你的问题：")
qv = embed([question])[0]

pairs = []
for i in range(len(vecs)):
    pairs.append((cos(qv, vecs[i]), i))
pairs.sort(reverse=True)
top = pairs[:3]

print()
print(f"命中 {len(top)} 块（按相似度从高到低）：")
for score, i in top:
    lines = sections[i].strip().split("\n")
    title = lines[0][:26]                                 # 第一行是父标题
    if len(lines) > 1 and lines[1].startswith("### "):
        title = title + " > " + lines[1][:20]              # 拼上子标题
    print(f"   {score:.4f}  {title}")


# ================= 第 4 步：拼资料 + 回答 =================
chunks = []
for score, i in top:
    chunks.append(sections[i])
context = "\n\n".join(chunks)

prompt = f"""请只根据下面的资料回答问题。资料里没有的，就说"资料里没提到"，不要自己编。

【资料】
{context}

【问题】
{question}"""

print()
print("【AI 回答】")
print(ask(prompt))