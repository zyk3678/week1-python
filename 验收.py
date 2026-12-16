import sqlite3
连接 = sqlite3.connect("验收.db")
游标 = 连接.cursor()
游标.execute("DROP TABLE IF EXISTS records")

游标.execute("""
    CREATE TABLE IF NOT EXISTS records ( 
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount REAL,
    category TEXT,
    date TEXT
    )
""")
游标.execute("PRAGMA table_info(records)")
print(游标.fetchall())     # 打印真实的列名 + 类型 + 是否主键
游标.execute("INSERT INTO records (amount, category, date) VALUES (?, ?, ?)", (50, "吃饭", "2026-12-12") )
游标.execute("INSERT INTO records (amount, category, date)  VALUES (?,?,?)", (8, "交通", "2026-12-12"))
连接.commit()
游标.execute("SELECT * FROM records WHERE amount > ?", (20,))
print(游标.fetchall())
游标.execute("SELECT category, SUM(amount) AS 总额 FROM records GROUP BY category ORDER BY 总额 DESC")
print(游标.fetchall())
游标.execute("UPDATE records SET amount = ? WHERE id = ?", (30, 1))
连接.commit()
游标.execute("DELETE FROM records WHERE id = ?", (2,))
连接.commit()
游标.execute("SELECT * FROM records")
print("最后：", 游标.fetchall())      # 应该只剩 (1, 30.0, '吃饭', ...)
连接.close()
