import time
from fastapi import FastAPI
from pydantic import BaseModel
from rag_core import load_chunks, get_vecs, retrieve, ask, title_of
import uvicorn

app = FastAPI(title="设备报警问答接口")

@app.get("/")
def 首页():
    return {"状态": "ok", "知识库": 知识库文件, "块数": len(块)}

@app.get("/ping")
def 心跳():
    return {"pong": True}



知识库文件 = "设备报警日志示例_v2.md"                              # 用哪份知识库文件？
块 = load_chunks(知识库文件)
向量, 命中缓存 = get_vecs(块, 知识库文件)

class 提问(BaseModel):
    question: str
    top_k: int = 3

@app.post("/ask")
def 问答(请求: 提问):
    问题 = 请求.question
    开始 = time.time()
    try:

        picked, top, info = retrieve(问题, 块, 向量, 请求.top_k)     # 两段式检索
    except Exception as e:
        return {"question": 问题, "error": f"检索失败：{e}", "elapsed": round(time.time() - 开始, 2)}

    if len(picked) == 0:                                     # 库里没资料，直接回
        return {
            "question": 问题,
            "answer": "知识库里没有这个问题的资料",
            "sources": [],
            "score": round(top[0][0], 4),
            "elapsed": round(time.time() - 开始, 2),
        }

    资料 = ""
    依据 = []
    for 序号, i in enumerate(picked, start=1):               # 序号从 1 开始
        资料 = 资料 + f"[{序号}] " + 块[i] + "\n\n"
        依据.append(f"[{序号}] " + title_of(块[i]))                   # 出处：第几块 + 它的标题

    提示词 = f"""请只根据【资料】回答问题。资料里没有的，就说"资料里没提到"，不要自己编。

【资料】
{资料}

【标注要求】答案里每条信息后面用方括号标出来自第几块，例如"先断电等 5 分钟[1]"。只能标 [1] 到 [{len(picked)}]。

【问题】
{问题}"""

    try:
        答案 = ask(提示词)
    except Exception as e:
        return {"question": 问题,"error": f"AI 调用失败：{e}" , "elapsed": round(time.time() - 开始, 2)}


    return {
    "question": 问题,
    "answer": 答案,
    "sources": 依据,
    "score": round(top[0][0], 4),
    "elapsed": round(time.time() - 开始, 2),
}
if __name__ == "__main__":uvicorn.run(app, host="127.0.0.1", port=8000)