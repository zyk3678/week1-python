import json                                              # json 数据格式工具箱
import requests                                          # requests 上网工具箱
from config import API_KEY, BASE_URL, MODEL              # 密钥、网址、模型名

with open("账本.json", "r", encoding="utf-8") as f:      # r 读模式
    records = json.load(f)                               # 文件 → 列表


def total(records):
    s = 0                                                # 累加起手式
    for rec in records:                                  # rec 是"一笔"，records 是"全部"
        s = s + rec["amount"]                            # 用 rec，不是 records
    return s                                             # 靠左：循环结束后才执行


def classify(records):
    by_category = {}                                     # 空字典
    for rec in records:
        c = rec["category"]                              # 先把类别取出来，叫 c
        if c in by_category:                             # 查 by_category 里有没有这个类别
            by_category[c] = by_category[c] + rec["amount"]
        else:
            by_category[c] = rec["amount"]               # 第一次见，建一个
    return by_category                                   # 别忘了 return


# ===== 先算好，再拼提示词 =====
heji = total(records)                                    # 总支出
fenlei = classify(records)                               # 分类统计

print("总支出：", heji)
print("分类：", fenlei)
print()

prompt = f"""我的记账记录：
分类统计：{fenlei}
总支出：{heji} 元

请分析我的消费习惯，指出 2 个可以改进的地方，100 字以内。"""

url = BASE_URL + "/chat/completions"                     # 网址 = 基础地址 + 接口路径
headers = {"Authorization": "Bearer " + API_KEY}         # Bearer 后面有一个空格
data = {
    "model": MODEL,
    "messages": [{"role": "user", "content": prompt}],   # 列表套字典
}

try:
    resp = requests.post(url, headers=headers, json=data, timeout=60)
    reply = resp.json()["choices"][0]["message"]["content"]   # 取回答要穿三层
    print("【AI 分析】")
    print(reply)
except Exception as e:
    print("请求失败：", str(e))