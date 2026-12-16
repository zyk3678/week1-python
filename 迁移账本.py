# 迁移账本.py —— 第 59 天：把 JSON 老数据搬进 SQLite
import json
import sqlite3

连接 = sqlite3.connect("记账.db")
游标 = 连接.cursor()

# ===== 第 0 步：确保表存在（可能你还没跑过 jizhang_db.py）=====
游标.execute("""
    CREATE TABLE IF NOT EXISTS records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        amount REAL,
        category TEXT,
        date TEXT
    )
""")

# ===== 第 1 步：读旧数据 =====
with open("账本.json", encoding="utf-8") as f:      # with 会自动关文件
    旧数据 = json.load(f)                            # 变成 Python 的列表
print("json 里共有", len(旧数据), "笔")

# ===== 第 2 步：先清空（幂等：跑几次结果都一样）=====
游标.execute("DELETE FROM records")
print("已清空 records 表")

# ===== 第 3 步：逐条插入 =====
for 笔 in 旧数据:                                    # 一条一条搬
    游标.execute(
        "INSERT INTO records (amount, category, date) VALUES (?, ?, ?)",
        (
            笔["amount"],                            # 金额一定有
            笔["category"],                          # 类别一定有
            笔.get("date", "未知"),                   # 日期可能没有，用 get 兜底
        ),
    )
连接.commit()                                         # 循环外提交一次
print("已插入", len(旧数据), "笔")

# ===== 第 4 步：校验条数 =====
游标.execute("SELECT COUNT(*) FROM records")
数据库条数 = 游标.fetchone()[0]                       # fetchone() 返回 (10,)，取 [0]

if 数据库条数 == len(旧数据):
    print(f"✅ 迁移成功：json {len(旧数据)} 笔，数据库 {数据库条数} 笔")
else:
    print(f"❌ 条数不对：json {len(旧数据)} 笔，数据库 {数据库条数} 笔")

# ===== 第 5 步：顺便看一眼汇总（迁移后的数据对不对）=====
游标.execute("""
    SELECT category, SUM(amount) AS 总额
    FROM records
    GROUP BY category
    ORDER BY 总额 DESC
""")
print("\n--- 迁移后的分类汇总 ---")
for 类别, 总额 in 游标.fetchall():
    print(f"{类别:<6}{总额:>8.2f} 元")

连接.close()