from openpyxl import load_workbook

wb = load_workbook("设备报警台账_原始.xlsx")
ws = wb.active

表头行 = 0
for 行号, row in enumerate(ws.iter_rows(values_only=True), start=1):
    if "报警代码" in row:
        表头行 = 行号
        break
print("表头在第", 表头行, "行")

统计 = {}
停机 = {}
总停机 = 0
有效行 = 0

for row in ws.iter_rows(min_row=表头行 + 1, values_only=True):
    序号, 时间, 设备, 代码, 处理人, 分钟 = row

    if 代码 is None or str(代码).strip() == "":
        continue

    代码 = str(代码).strip().upper()

    if isinstance(分钟, str):
        分钟 = int(分钟.replace("分钟", "").strip())
    分钟 = int(分钟 or 0)

    有效行 = 有效行 + 1
    统计[代码] = 统计.get(代码, 0) + 1
    停机[代码] = 停机.get(代码, 0) + 分钟
    总停机 = 总停机 + 分钟

    print("  ", 代码, str(处理人).strip(), 分钟)

print("有效行：", 有效行)
print("按代码分组：", 统计)
print("总停机：", 总停机, "分钟")
print("代码停机时间", 停机)
from openpyxl import Workbook
from openpyxl.styles import Font

wb写 = Workbook()
ws写 = wb写.active
ws写.title = "12月日报"

ws写.append(["报警代码", "条数", "停机分钟", "停机占比"])

for 代码 in 统计:
    占比=停机[代码]/总停机
    ws写.append([代码, 统计[代码], 停机[代码], f"{占比:.1%}"])

ws写.append(["合计", 有效行, 总停机, "100%"])

for cell in ws写[1]:
    cell.font = Font(bold=True)

ws写.column_dimensions["A"].width = 12
ws写.column_dimensions["B"].width = 8
ws写.column_dimensions["C"].width = 12
ws写.column_dimensions["D"].width = 12

wb写.save("设备报警日报.xlsx")
print("日报已生成")

