# jizhang_db.py —— 第 58 天：记账本的数据库版（最小可用）
import sqlite3
import datetime

数据库名 = "记账.db"


def 建表(游标):
    """没有 records 表就建一张（IF NOT EXISTS 保证可以重复运行）"""
    游标.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,   -- 自增编号
            amount REAL,                            -- 金额（小数）
            category TEXT,                          -- 类别
            date TEXT                               -- 日期（存成文字）
        )
    """)
    游标.execute("CREATE INDEX IF NOT EXISTS idx_category ON records(category)")  # ← 加这一行
    游标.execute("CREATE INDEX IF NOT EXISTS idx_date ON records(date)")  # ← 和这一行


def 记一笔(连接, 金额, 类别):
    """插入一笔记录，日期自动取今天"""
    游标 = 连接.cursor()                                  # 函数内部自己拿笔
    游标.execute(
        "INSERT INTO records (amount, category, date) VALUES (?, ?, ?)",
        (金额, 类别, str(datetime.date.today())),          # 三个空位三个值
    )
    连接.commit()                                          # 写入必须提交，否则不保存

def 删除一笔(连接):
    """先列出来，再问 id，确认后删除"""
    游标 = 连接.cursor()
    游标.execute("SELECT * FROM records ORDER BY id")
    for 行 in 游标.fetchall():
        print(行)                                  # 先让用户看见所有 id

    try:
        编号 = int(input("要删哪一条（输入 id）："))
    except ValueError:
        print("id 要输数字")
        return

    # 先查出来给他看
    游标.execute("SELECT * FROM records WHERE id = ?", (编号,))
    目标 = 游标.fetchone()
    if 目标 is None:                                # fetchone 查不到会返回 None
        print("没有这个 id")
        return
    print("即将删除：", 目标)
    if input("确定吗？(y/n)：").strip().lower() != "y":
        print("已取消")
        return

    游标.execute("DELETE FROM records WHERE id = ?", (编号,))
    连接.commit()                                  # 删除要提交
    print("已删除")


def 按类别看明细(连接):
    """输入类别，按金额从大到小列出"""
    类别 = input("类别：").strip()
    游标 = 连接.cursor()
    游标.execute("""
        SELECT id, amount, date
        FROM records
        WHERE category = ?
        ORDER BY amount DESC
    """, (类别,))
    结果 = 游标.fetchall()
    if len(结果) == 0:
        print("这个类别没有记录")
        return
    for 编号, 金额, 日期 in 结果:
        print(f"{编号:<4}{金额:>8.2f} 元   {日期}")


def 看汇总(连接):
    """按类别汇总金额，从大到小排"""
    游标 = 连接.cursor()
    游标.execute("""
        SELECT category, SUM(amount) AS 总额
        FROM records
        GROUP BY category
        ORDER BY 总额 DESC
    """)
    print("--- 分类汇总（从大到小）---")
    for 类别, 总额 in 游标.fetchall():
        print(f"{类别:<6}{总额:>8.2f} 元")                # 左对齐类别，右对齐金额


def main():
    连接 = sqlite3.connect(数据库名)
    游标 = 连接.cursor()
    建表(游标)                                            # 启动先确保表存在
    连接.commit()

    while True:
        print("\n1.记一笔  2.分类汇总  3.删除一笔  4.按类别看明细  5.退出")
        选择 = input("请选择：").strip()

        if 选择 == "1":
            try:
                金额 = float(input("金额："))              # 转成小数，SUM 才算得对
            except ValueError:                             # 用户输了"五十"这种
                print("金额要输数字，比如 12.5")
                continue
            类别 = input("类别（吃饭/交通/购物/其他）：").strip()
            记一笔(连接, 金额, 类别)
            print("已记账")
        elif 选择 == "2":
            看汇总(连接)
        elif 选择 == "3":
            删除一笔(连接)
        elif 选择 == "4":
            按类别看明细(连接)
        elif 选择 == "5":
            print("再见")
            break
        else:
            print("没有这个选项")

    连接.close()                                          # 最后关掉


if __name__ == "__main__":
    main()