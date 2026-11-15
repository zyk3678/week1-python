import json
import requests
from config import API_KEY, BASE_URL, MODEL

def ai_fenxi(records):

    with open("账本.json","r",encoding="utf-8") as f:
        records=json.load(f)
    print("一共",len(records),"笔帐")
    print(records)

    total=0
    by_category={}
    for rec in records:
        total=total + rec["amount"]
        c=rec["category"]
        if c in by_category:
            by_category[c]=by_category[c]+rec["amount"]
        else :
            by_category[c]=rec["amount"]
    print("总支出",total,"元")
    print(by_category)

    text=""
    for rec in records:
        text=text+f"{rec['category']} {rec['amount']}元\n"
    print(text)
    prompt = f"""我的记账记录如下：
    {text}
    总支出：{total} 元
    分类统计：{by_category}
    请分析我的消费习惯，指出 2 个可以改进的地方，100 字以内。"""

    url = BASE_URL + "/chat/completions"
    headers = {"Authorization": "Bearer " + API_KEY}

    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }

    resp= requests.post(url, headers=headers, json=data, timeout=60)
    reply = resp.json()["choices"][0]["message"]["content"]
    return reply

if __name__ == "__main__":
    with open("账本.json", "r", encoding="utf-8") as f:
        records=json.load(f)
        result = ai_fenxi(records)
        print(result)