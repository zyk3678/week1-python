import json                                              # json 数据格式工具箱
import datetime                                          # datetime 日期工具箱
import requests                                          # requests 上网工具箱
import streamlit as st                                   # streamlit 网页工具箱，外号 st
from config import API_KEY, BASE_URL, MODEL              # 密钥、网址、模型名

CATEGORIES = ["吃饭", "交通", "购物", "学习", "娱乐", "租房", "其他"]   # 类别白名单


def load():
    """读账本；文件不存在就返回空列表"""
    try:
        with open("账本.json", "r", encoding="utf-8") as f:      # r 读模式
            return json.load(f)                                  # 文件 → 列表
    except FileNotFoundError:                                    # 文件不存在
        return []                                                # 给个空列表


def save(records):
    """把账本写回文件"""
    with open("账本.json", "w", encoding="utf-8") as f:          # w 写模式
        json.dump(records, f, ensure_ascii=False, indent=2)


records = load()                                          # 每次重跑都重新读一遍最新数据

st.title(" AI记账本")                                 # 大标题

# ================= 区域一：记一笔 =================
st.subheader("记一笔")                                    # subheader 次级标题
amount = st.number_input("金额", min_value=0.0, step=1.0)  # 数字输入框，step 是每次加多少
category = st.selectbox("类别", CATEGORIES)                # 下拉框，选项来自白名单

if st.button("保存"):                                      # 按钮被点的那一轮才进这里
    if amount <= 0:                                        # 金额不合法
        st.error("金额必须大于 0")                          # 红色错误条
    else:
        today = datetime.date.today()                       # 今天
        records.append({"amount": float(amount),              # 追加这一笔
                        "category": category,
                        "date": str(today)})                  # 日期转成文字
        save(records)                                         # 写回文件
        st.success(f"已记：{category} {amount:.2f} 元")       # 绿色成功条

# ================= 区域二：删除最后一笔 =================
if st.button("删除最后一笔"):
    if len(records) == 0:
        st.warning("没有账可删")                             # 黄色警告条
    else:
        last = records.pop()                                 # 取出并删除最后一个
        save(records)
        st.success(f"已删除：{last['category']} {last['amount']:.2f} 元")

# ================= 区域三：统计 =================
s = 0                                                     # 累加起手式
for rec in records:
    s = s + rec["amount"]

st.metric("总支出", f"{s:.2f} 元")                         # 数字卡片
st.write("共", len(records), "笔记录")                     # 普通文字

# ================= 区域四：分类柱状图 =================
by_category = {}                                          # 空字典
for rec in records:
    c = rec["category"]
    by_category[c] = by_category.get(c, 0) + rec["amount"]  # get：没见过就按 0 累加

if len(by_category) > 0:
    st.subheader("分类占比")
    st.bar_chart(by_category)                              # 直接给字典，自动画柱状图

# ================= 区域五：AI 分析 =================
st.subheader("AI 分析")

if st.button("让 AI 分析我的消费"):
    with st.spinner("AI 正在思考，请稍等..."):               # spinner 转圈提示
        text = ""                                          # 拼明细文字
        for rec in records:
            text = text + f"{rec['category']} {rec['amount']} 元\n"

        prompt = f"""我的记账记录：
{text}总支出：{s} 元
分类统计：{by_category}

请分析我的消费习惯，指出 2 个问题、给 2 条建议，150 字以内。"""

        url = BASE_URL + "/chat/completions"              # 聊天接口地址
        headers = {"Authorization": "Bearer " + API_KEY}  # 信封：出示钥匙
        data = {
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
        }

        try:
            resp = requests.post(url, headers=headers, json=data, timeout=60)
            reply = resp.json()["choices"][0]["message"]["content"]   # 取回答
            st.write(reply)
        except Exception as e:
            st.error("调用失败：" + str(e))                  # 红色错误条

# ================= 区域六：明细 =================
st.subheader("明细")
for rec in records:
    d = rec.get("date", "无日期")                           # 老数据没有 date 字段
    st.write(f"{d}　{rec['category']}　{rec['amount']:.2f} 元")