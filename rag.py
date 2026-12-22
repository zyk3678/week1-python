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
BATCH_SIZE = 10                                          # v4 一次最多 10 段
RECALL_N = 5                                             # 粗筛捞几块
KEEP_N = 2                                               # 精排留几块


def embed(texts):
    """把一批文字变成向量（自动分批）"""
    result = [None] * len(texts)
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start:start + BATCH_SIZE]
        data = {"model": "text-embedding-v4", "input": batch}
        resp = requests.post(EMBED_URL, headers=HEADERS, json=data, timeout=60)
        for it in resp.json()["data"]:
            result[start + it["index"]] = it["embedding"]
    return result


def cos(a, b):
    """余弦相似度"""
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot = dot + x * y
        na = na + x * x
        nb = nb + y * y
    if na == 0 or nb == 0:
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))


def ask(prompt):
    """发一次请求给 AI，返回回答文字"""
    data = {"model": MODEL, "messages": [{"role": "user", "content": prompt}]}
    resp = requests.post(CHAT_URL, headers=HEADERS, json=data, timeout=60)
    return resp.json()["choices"][0]["message"]["content"]


# ================= 第 1 步：切块 =================
with open(DOC_FILE, "r", encoding="utf-8") as f:
    doc = f.read()

sections = []
current = ""
parent = ""
for line in doc.split("\n"):
    if line.startswith("## "):
        if current.strip() != "":
            sections.append(current)
        parent = line
        current = line + "\n"
    elif line.startswith("### "):
        if current.strip() != "":
            sections.append(current)
        current = parent + "\n" + line + "\n"
    else:
        current = current + line + "\n"
if current.strip() != "":
    sections.append(current)

clean = []
for s in sections:
    if len(s.strip()) >= 20:
        clean.append(s)
sections = clean

print(f"切了 {len(sections)} 块")


# ================= 第 2 步：算向量（带缓存）=================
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


# ================= 第 3 步：粗筛（向量召回）=================
question = input("输入你的问题：")
qv = embed([question])[0]

pairs = []
for i in range(len(vecs)):
    pairs.append((cos(qv, vecs[i]), i))
pairs.sort(reverse=True)
top = pairs[:RECALL_N]                                   # 捞前 5 块

print()
print(f"粗筛 {len(top)} 块：")
for score, i in top:
    lines = sections[i].strip().split("\n")
    title = lines[0][:24]
    if len(lines) > 1 and lines[1].startswith("### "):
        title = title + " > " + lines[1][:16]
    print(f"   {score:.4f}  {title}")


# ================= 第 4 步：精排（让 AI 只回编号）=================
candidates = []                                          # 编号后的候选资料
for k in range(len(top)):
    idx = top[k][1]                                      # top[k] 是 (分数, 编号)
    candidates.append(f"【资料{k + 1}】\n{sections[idx]}")
candidate_text = "\n\n".join(candidates)

pick_prompt = f"""下面有 {len(top)} 段资料，编号 1 到 {len(top)}。

{candidate_text}

【问题】
{question}

请只回答与这个问题最相关的 {KEEP_N} 段资料编号，用英文逗号隔开，例如：1,4
只输出编号，不要解释，不要输出别的字。"""

raw = ask(pick_prompt)                                   # 例如 "2,5"
print(f"\nAI 精排结果：{raw.strip()}")

raw = raw.replace("，", ",")                             # 全角逗号统一成半角
picked = []                                              # 挑中的块编号（全局）
for part in raw.split(","):
    part = part.strip()
    if part.isdigit():                                   # 确认是数字再转
        n = int(part)
        if 1 <= n <= len(top):                           # 编号在范围内
            picked.append(top[n - 1][1])                 # 第 n 段 → top 里第 n-1 项
picked = picked[:KEEP_N]                                 # 多的砍掉

if len(picked) == 0:                                     # 兜底：AI 不听话
    print("AI 没按格式回，退回向量排序")
    picked = [top[0][1], top[1][1]]


# ================= 第 5 步：用挑中的块回答 =================
chunks = []
for i in picked:
    chunks.append(sections[i])
    lines = sections[i].strip().split("\n")
    print(f"   ✔ {lines[0][:24]}")
context = "\n\n".join(chunks)

answer_prompt = f"""请只根据下面的资料回答问题。资料里没有的，就说"资料里没提到"，不要自己编。

【资料】
{context}

【问题】
{question}"""

print()
print("【AI 回答】")
print(ask(answer_prompt))

#
#
PowerShell