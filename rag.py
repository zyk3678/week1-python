import json                                               # json 数据格式工具箱
import math                                               # math 数学工具箱（要开平方）
import requests                                           # requests 上网工具箱
from config import API_KEY, BASE_URL, MODEL               # 密钥、网址、模型名

CHAT_URL = BASE_URL + "/chat/completions"                 # 聊天接口
EMBED_URL = BASE_URL + "/embeddings"                      # 向量接口（新的）
HEADERS = {"Authorization": "Bearer " + API_KEY}          # 信封：出示钥匙


def embed(texts):
    """把一批文字变成向量，返回「列表的列表」"""
    data = {"model": "text-embedding-v4", "input": texts}
    resp = requests.post(EMBED_URL, headers=HEADERS, json=data, timeout=60)
    items = resp.json()["data"]                           # 每项含 index 和 embedding

    result = [None] * len(texts)                          # 先造一排等长的空位
    for it in items:
        result[it["index"]] = it["embedding"]              # 按它给的编号回填
    return result


def cos(a, b):
    """余弦相似度：看两个向量的方向有多一致（-1 ~ 1，越接近 1 越像）"""
    dot = 0.0                                             # dot 点积
    na = 0.0                                              # a 的平方和
    nb = 0.0                                              # b 的平方和
    for x, y in zip(a, b):                                # zip 一一配对
        dot = dot + x * y
        na = na + x * x
        nb = nb + y * y
    if na == 0 or nb == 0:                                # 防止除以 0
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))


def ask(prompt):
    """发一次请求给 AI，返回回答文字"""
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }
    resp = requests.post(CHAT_URL, headers=HEADERS, json=data, timeout=60)
    return resp.json()["choices"][0]["message"]["content"]


# ================= 第 1 步：读文档 + 切块 =================
with open("README.md", "r", encoding="utf-8") as f:
    doc = f.read()

sections = []
current = ""
for line in doc.split("\n"):
    if line.startswith("## ") and current != "":
        sections.append(current)
        current = line + "\n"
    else:
        current = current + line + "\n"
if current.strip() != "":
    sections.append(current)

print(f"切了 {len(sections)} 块，正在算向量（约 3 秒）...")

# ================= 第 2 步：给每一块算向量 =================
vecs = embed(sections)                                    # 一次请求，9 块一起算
print("每块向量维度：", len(vecs[0]))
print()

# ================= 第 3 步：检索 + 回答 =================
question = input("输入你的问题：")

qv = embed([question])[0]                                 # 问题也变成向量

# 选秀：第一轮挑冠军，划掉；第二轮在剩下的人里再挑一个
picked = []                                               # 挑中的块编号
used = []                                                 # 已经挑过的编号

for k in range(2):                                        # 挑 2 块
    best_i = -1                                           # 最佳编号
    best_score = -1.0                                     # 最佳分数
    for i in range(len(vecs)):                            # 每一块都打分
        if i in used:                                     # 已经挑过了
            continue                                      # 跳过
        s = cos(qv, vecs[i])
        if s > best_score:                                # 比当前最佳还高
            best_score = s
            best_i = i
    used.append(best_i)
    picked.append(best_i)

print(f"命中 {len(picked)} 块：")
for i in picked:
    title = sections[i].strip().split("\n")[0][:30]        # 每块第一行是标题
    print(f"   相似度 {cos(qv, vecs[i]):.4f}  {title}")

context = "\n\n".join([sections[i] for i in picked])      # 拼成资料

prompt = f"""请只根据下面的资料回答问题。资料里没有的，就说"资料里没提到"，不要自己编。

【资料】
{context}

【问题】
{question}"""

print()
print("【AI 回答】")
print(ask(prompt))