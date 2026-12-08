import sqlite3
连接 = sqlite3.connect("账本.db")
游标 = 连接.cursor()

游标.execute("""
    CREATE TABLE IF NOT EXISTS transactions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        amount REAL,
        category TEXT,
        date TEXT
    )
""")
游标.execute("INSERT INTO transactions (amount, category, date) VALUES (?,?,?)",
             (50,"吃饭","2026-12-07"),
             )
游标.execute(
    "INSERT INTO transactions (amount, category, date) VALUES (?, ?, ?)",
    (16, "吃饭", "2026-12-07"),                    # 第三笔
)
连接.commit()                                      # ⑤ 写操作必须 commit，否则不保存

# ⑥ 查询全部并打印
游标.execute("SELECT * FROM transactions")
全部 = 游标.fetchall()                             # fetchall() = 把所有结果一次取出来
for 行 in 全部:
    print(行)                                      # 每行是元组：(id, amount, category, date)

连接.close()