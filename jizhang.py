import json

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
        with open("账本.json","r",encoding="utf-8") as f:
            records=json.load(f)
    except FileNotFoundError:
        return []
records = load()

while True:
    print()
    print("=====记账本=====")
    print("1.记一笔")
    print("2.记总额")
    print("3.查明细")
    print("4.退出")

    choice=input("请选择：")
    if choice=="1":
        try:
           amount=float(input("金额："))
        except ValueError:
            print("金额必须是数字，请重新输入")
            continue

        category=input("类别：")
        app_record(records, amount, category)
        save(records)
        print("记好了")
    elif choice=="2":
        print("总支出：",total(records),"元")

    elif choice=="3":
        show_all(records)

    elif choice=="4":
        save(records)
        print("再见")
        break

    else:
        print("没有这个选项，请输入1~4")



