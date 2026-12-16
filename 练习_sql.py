import sqlite3
连接 = sqlite3.connect("账本.db")
游标 = 连接.cursor()


游标.execute(
    "INSERT INTO transactions (amount, category, date) VALUES (?, ?, ?)",
    (8, "交通", "2026-12-07"),                    # 第三笔
)
连接.commit()                                      # ⑤ 写操作必须 commit，否则不保存

print("--- 所有吃饭 ---")
游标.execute("SELECT * FROM transactions WHERE category = ?", ("吃饭",))
for 行 in 游标.fetchall():
    print(行)

print("--- 金额大于 20 ---")
游标.execute("SELECT * FROM transactions WHERE amount > ?", (20,))
for 行 in 游标.fetchall():
    print(行)

print("--- 只看 2026-12-07 ---")
游标.execute("SELECT * FROM transactions WHERE date = ?", ("2026-12-07",))
for 行 in 游标.fetchall():
    print(行)

print("--- 分类汇总 ---")
游标.execute("""
    SELECT category,SUM(amount) AS 总额 FROM transactions GROUP BY category""")
for 类别, 总额 in 游标.fetchall():            # 两个值，可以直接拆开接
    print(类别, 总额)
print("--- 每个类别几笔 ---")
游标.execute("""
    SELECT category, COUNT(*) AS 笔数 FROM transactions GROUP BY category""")
for 类别, 笔数 in 游标.fetchall():
    print(类别, 笔数)

连接.close()