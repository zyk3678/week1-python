import sqlite3

连接 = sqlite3.connect("记账.db")
游标 = 连接.cursor()

游标.execute("SELECT * FROM records")
for 行 in 游标.fetchall():
    print(行)

游标.execute("UPDATE records SET amount = ? WHERE id = ?", (100, 3))
连接.commit()                                    # 改完要确认
游标.execute("SELECT * FROM records WHERE id = 3")
print("改完：", 游标.fetchone())

游标.execute("UPDATE records SET amount = 0")    # 故意全表清零
print("被改了几行：", 游标.rowcount)                    # 提示 3
连接.rollback()                                    # 撤回！
游标.execute("SELECT COUNT(*) FROM records WHERE amount = 0")
print("撤销后金额为 0 的行数：", 游标.fetchone()[0])   # 应该是 0

# ===== 任务 3：插入后撤消 =====
游标.execute("INSERT INTO records (amount, category, date) VALUES (?, ?, ?)",
             (999, "测试", "2026-12-11"))
游标.execute("SELECT COUNT(*) FROM records")
print("插入后总数：", 游标.fetchone()[0])                     # 应该是 11
连接.rollback()                                     # 撤回，不要 commit
游标.execute("SELECT COUNT(*) FROM records")
print("撤销后总数：", 游标.fetchone()[0])                     # 应该回到 10

连接.close()