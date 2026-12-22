from openpyxl import Workbook, load_workbook

wb=Workbook()
ws=wb.active
print("工作表名字" ,ws.title)

ws.append(["时间","设备", "报警代码" ,"处理人"])
ws.append(["2026-12-22 09:10", "3号机器人", "E02", "张三"])
ws.append(["2026-12-22 10:25", "3号机器人", "E02", "张三"])
ws.append(["2026-12-22 14:02", "5号焊机", "E01", "李四"])
wb.save("设备报警记录.xlsx")
print("写完了")
from openpyxl import load_workbook

wb2=load_workbook("设备报警记录.xlsx")
ws2=wb2.active

条数 = 0
for row in ws2.iter_rows(values_only=True):
    print(row)
    条数 = 条数 + 1

print("一共",条数,"行(含表头)")

e02 = 0
for row in ws2.iter_rows(values_only=True):
    if row[2] == "E02":                # 第 3 列（索引 2）是报警代码
        e02 = e02 + 1
print("E02 报警：", e02, "条")