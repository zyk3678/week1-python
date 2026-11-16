import json
import requests
from config import API_KEY, BASE_URL, MODEL

def app_record(records,amount,category):
    records.append({"amount":amount,"category":category})

def total(records):
    s=0
    for r in records:
        s=s+r["amount"]
    return s

def show_all(records):
    if len(records)==0:
        print("还没有记帐")
        return
    for r in records:
        print(r["category"],":",r["amount"])

def save(records):
    with open("账本.json","w",encoding="utf-8") as f:
        json.dump(records,f,ensure_ascii=False, indent=2)
def load():
    try:
        with open("账本.json", "r", encoding="utf-8") as f:
            records = json.load(f)


    except FileNotFoundError:
        return []
    return records
records = load()
def ai_fenxi(records):



    total=0
    by_category={}
    for rec in records:
        total=total + rec["amount"]
        c=rec["category"]
        if c in by_category:
            by_category[c]=by_category[c]+rec["amount"]
        else :
            by_category[c]=rec["amount"]


    text=""
    for rec in records:
        text=text+f"{rec['category']} {rec['amount']}元\n"

    prompt = f"""我的记账记录如下：
{text}总支出：{total} 元
分类统计：{by_category}
请分析我的消费习惯，指出 2 个可以改进的地方，100 字以内。"""

    url = BASE_URL + "/chat/completions"
    headers = {"Authorization": "Bearer " + API_KEY}

    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }
    try:
        resp= requests.post(url, headers=headers, json=data, timeout=60)
        reply = resp.json()["choices"][0]["message"]["content"]
        return reply.replace("**","")
    except Exception as e:
        return "分析失败：" + str(e)



while True:
    print()
    print("=====记账本=====")
    print("1.记一笔")
    print("2.记总额")
    print("3.查明细")
    print("4.AI分析")
    print("5.退出")

    choice=input("请选择：")
    if choice=="1":
        try:
           amount=float(input("金额："))
        except ValueError:
            print("金额必须是数字，请重新输入")
            continue

        category=input("类别：")
        category = input("类别：").strip()
        if category=="":
            print("类别不能为空，请重新选择")
            continue

        app_record(records, amount, category)
        save(records)
        print("记好了")
    elif choice=="2":
        print("总支出：",total(records),"元")

    elif choice=="3":
        show_all(records)

    elif choice == "4":                              # ← 新增这一支
        if len(records) == 0:                        # 没有记录就先提示
            print("还没有账，先记一笔")
        else:
            print("AI 正在分析，请稍等...")            # 提醒：要等十几秒
            result = ai_fenxi(records)
            for line in result.split("\n"):  # 按换行切开，逐行打印
                if line.strip() != "":  # 跳过空行
                    print("  " + line)


    elif choice == "5":                              # ← 原来的 "4" 改成 "5"
        save(records)
        print("再见")
        break



