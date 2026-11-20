import json                                 # json 数据格式工具箱
import datetime                             # datetime 日期工具箱
import requests                             # requests 上网工具箱
from config import API_KEY, BASE_URL, MODEL # 从 config.py 拿：密钥、网址、模型名
CATEGORIES = ["吃饭", "交通", "购物", "学习", "娱乐", "租房", "其他"]


def app_record(records, amount, category):
    today = datetime.date.today()  # today 今天
    records.append({"amount": amount, "category": category, "date": str(today)})
    """记一笔：往列表里追加一个字典"""



def total(records):
    """算总支出"""
    s = 0
    for r in records:
        s = s + r["amount"]
    return s


def fenlei(records):
    """按类别统计金额，返回一个字典（不打印、不保存，只算）"""
    by_category = {}
    for rec in records:
        c = rec["category"]
        if c in by_category:
            by_category[c] = by_category[c] + rec["amount"]
        else:
            by_category[c] = rec["amount"]
    return by_category


def show_all(records):
    """显示所有明细"""
    if len(records) == 0:
        print("还没有记帐")
        return
    for r in records:
        d = r.get("date", "无日期")  # get 安全取值：老账没有 date 就不报错
        print(f"{d}  {r['category']} : {r['amount']:>10.2f}")


def save(records):
    """把账本写进 账本.json"""
    with open("账本.json", "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def load():
    """从 账本.json 读出账本；文件不存在就返回空列表"""
    try:
        with open("账本.json", "r", encoding="utf-8") as f:
            records = json.load(f)
    except FileNotFoundError:
        return []
    return records


def load_budget():
    """从 预算.json 读出预算；文件不存在就返回空字典"""
    try:
        with open("预算.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_budget(budget):
    """把预算写进 预算.json"""
    with open("预算.json", "w", encoding="utf-8") as f:
        json.dump(budget, f, ensure_ascii=False, indent=2)


def check_budget(records, budget, category):
    """检查这个类别是否超预算。超了返回提示文字，没超返回空字符串"""
    if category not in budget:              # 这个类别没设预算
        return ""

    limit = budget[category]                # limit 限额

    spent = 0                               # spent 已花
    for rec in records:
        if rec["category"] == category:     # 只看这一类
            spent = spent + rec["amount"]

    if spent > limit:
        return f"⚠️ {category} 已花 {spent:.2f} 元，超过预算 {limit:.2f} 元！"

    return ""


def ai_fenxi(records):
    """让 AI 分析账本。成功返回字典，失败返回 {"错误": "原因"}"""

    # ===== 1. 统计（都用现成的函数）=====
    heji = total(records)                   # 合计
    by_category = fenlei(records)           # 按类别统计

    # ===== 2. 拼成明细文字 =====
    text = ""
    for rec in records:
        text = text + f"{rec['category']} {rec['amount']} 元\n"

    # ===== 3. 拼提示词：要求 AI 只输出 JSON =====
    prompt = f"""我的记账记录：
{text}总支出：{heji} 元
分类统计：{by_category}

请只输出一个 JSON 对象，不要任何解释文字，不要用 ``` 包裹。格式：
{{"总评价": "一句话总结", "问题": ["问题1", "问题2"], "建议": ["建议1", "建议2"]}}"""

    # ===== 4. 发给 AI =====
    url = BASE_URL + "/chat/completions"
    headers = {"Authorization": "Bearer " + API_KEY}
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }

    try:
        resp = requests.post(url, headers=headers, json=data, timeout=60)
        raw = resp.json()["choices"][0]["message"]["content"]   # raw 原始回答

        try:
            return json.loads(raw)                              # 文字 → 字典
        except Exception:
            return {"错误": "AI 返回的不是标准 JSON：" + raw[:80]}

    except Exception as e:
        return {"错误": str(e)}                                 # 网络失败


def ji_ai(sentence):
    """把一句人话解析成一笔账，返回字典。失败返回 {"错误": 原因}"""

    # 提示词：要求 AI 把句子"提取"成字段，并划好类别范围
    prompt = f"""把这句话解析成一笔记账记录，只输出一个 JSON 对象，不要任何解释，不要用 ``` 包裹。
格式：{{"amount": 金额数字, "category": "类别", "note": "简短备注"}}
category 只能从这些里选：吃饭、交通、购物、学习、娱乐、租房、其他
如果句子里没有金额，输出 {{"错误": "没找到金额"}}

句子：{sentence}"""

    url = BASE_URL + "/chat/completions"              # 聊天接口地址
    headers = {"Authorization": "Bearer " + API_KEY}  # 信封：出示钥匙
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }

    try:
        resp = requests.post(url, headers=headers, json=data, timeout=60)
        raw = resp.json()["choices"][0]["message"]["content"]   # raw 原始回答

        try:
            return json.loads(raw)                              # 文字 → 字典
        except Exception:
            return {"错误": "AI 没返回标准 JSON：" + raw[:80]}

    except Exception as e:
        return {"错误": str(e)}


def save_report(records, result):
    """把统计和 AI 分析写成一份 Markdown 报告，返回文件名"""
    today = datetime.date.today()           # 今天，例如 2026-11-18

    heji = total(records)                   # 合计
    by_category = fenlei(records)           # 按类别统计

    lines = []                              # 空列表，每行放一个元素
    lines.append(f"# 消费分析报告 {today}")
    lines.append("")                        # 空行 = Markdown 里分段
    lines.append(f"## 总支出：{heji:.2f} 元")
    lines.append("")
    lines.append("## 分类统计")

    for name, amt in by_category.items():   # items 同时拿键和值
        pct = amt / heji * 100              # pct 百分比
        lines.append(f"- {name}：{amt:.2f} 元（{pct:.1f}%）")

    lines.append("")
    lines.append("## AI 分析")
    lines.append("")
    lines.append(f"【总评价】{result['总评价']}")
    lines.append("")
    lines.append("【问题】")
    for i, item in enumerate(result["问题"], 1):
        lines.append(f"{i}. {item}")
    lines.append("")
    lines.append("【建议】")
    for i, item in enumerate(result["建议"], 1):
        lines.append(f"{i}. {item}")

    content = "\n".join(lines)              # 列表 → 一整段文字

    filename = f"报告_{today}.md"            # 文件名带日期
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)

    return filename


records = load()                            # 启动时先读账本
budget = load_budget()                      # 启动时先读预算

while True:
    print()
    print("=====记账本=====")
    print("1.记一笔")
    print("2.记总额")
    print("3.查明细")
    print("4.AI分析")
    print("5.一句话记账")
    print("6.设定预算")
    print("7.删除最后一笔")
    print("8.退出")

    choice = input("请选择：")

    if choice == "1":
        try:
            amount = float(input("金额："))
        except ValueError:
            print("金额必须是数字，请重新输入")
            continue

        category = input("类别：").strip()  # strip 去掉两头空格
        if category == "":
            print("类别不能为空，请重新选择")
            continue
        if category not in CATEGORIES:  # 不在白名单里
            print("类别只能填：", "、".join(CATEGORIES))  # join 把列表连成文字
            continue

        app_record(records, amount, category)
        save(records)
        print("记好了")

        msg = check_budget(records, budget, category)   # 检查是否超预算
        if msg != "":
            print(msg)

    elif choice == "2":
        print(f"总支出：{total(records):.2f} 元")

    elif choice == "3":
        show_all(records)

    elif choice == "4":
        if len(records) == 0:
            print("还没有账，先记一笔")
        else:
            print("AI 正在分析，请稍等...")
            result = ai_fenxi(records)      # 拿到字典

            if "错误" in result:             # 失败
                print("分析失败：", result["错误"])
            else:                            # 成功
                print()
                print("【总评价】", result["总评价"])
                print()

                print("【问题】")
                for i, item in enumerate(result["问题"], 1):
                    print(f"  {i}. {item}")

                print()
                print("【建议】")
                for i, item in enumerate(result["建议"], 1):
                    print(f"  {i}. {item}")
                print()

                filename = save_report(records, result)     # 生成报告文件
                print(f"报告已保存：{filename}")

    elif choice == "5":
        sentence = input("说一句话（例如：打车花了28块）：").strip()

        if sentence == "":                                   # 什么都没输入
            print("不能为空，请重新选择")
            continue

        print("AI 正在解析，请稍等...")
        info = ji_ai(sentence)                               # 拿到解析结果字典

        if "错误" in info:                                    # 解析失败
            print("没记上：", info["错误"])
        else:
            amount = float(info["amount"])                   # 保险：确保是小数
            category = info["category"]

            if category not in CATEGORIES:
                category = "其他"                             # 不在白名单里就归"其他"

            print(f"解析结果：{category} {amount:.2f} 元")
            app_record(records, amount, category)            # 记一笔
            save(records)                                    # 存文件
            print("记好了")

            msg = check_budget(records, budget, category)    # 检查是否超预算
            if msg != "":
                print(msg)

    elif choice == "6":
        category = input("类别（吃饭/交通/购物/学习/娱乐/租房）：").strip()

        if category == "":
            print("类别不能为空，请重新选择")
            continue

        old = budget.get(category, 0)                        # get 安全取值：没设过就是 0
        print(f"当前 {category} 的预算：{old:.2f} 元")

        try:
            limit = float(input("新的预算金额："))
        except ValueError:
            print("金额必须是数字，请重新选择")
            continue

        budget[category] = limit                             # 存进字典
        save_budget(budget)                                  # 写进文件
        print(f"已设置：{category} 预算 {limit:.2f} 元")

    elif choice == "7":
        if len(records) == 0:
            print("没有账可删")
        else:
            last = records.pop()                             # pop 弹出：取出最后一个并从列表删除
            save(records)
            print(f"已删除最后一笔：{last['category']} {last['amount']:.2f} 元")

    elif choice == "8":
        save(records)
        print("再见")
        break

    else:
        print("没有这个选项，请输入1~8")