二、基础语法（第 1–8 天，必须背）
输入输出
python


print("你好")                    # 输出
name = input("名字：")           # 输入（拿到的是文字）
类型转换
python


int("18")      # 文字 → 整数
float("3.5")   # 文字 → 小数
str(18)        # 数字 → 文字
判断
python


if 条件:
    ...
elif 条件:
    ...
else:
    ...
记住：冒号 + 缩进 4 格

循环
python


for i in range(5):        # 0,1,2,3,4
for i in range(1, 6):     # 1~5
for i in range(1, 11, 2): # 1,3,5,7,9（步长）

while 条件:
    ...                   # 记得改条件，否则死循环
跳出循环
python


break      # 整个循环结束
continue   # 跳过本轮
函数
python


def 名字(参数):
    return 结果
记住：先定义后调用；没 return 返回 None

列表
python


scores = [85, 92, 78]
scores[0]          # 第一个（索引从 0）
scores[-1]         # 最后一个
scores.append(100) # 追加
len() max() min() sum()
for s in scores:   # 遍历
字典
python


student = {"name": "小明", "age": 19}
student["name"]        # 取值
student["score"] = 90  # 改值或加新键
文件
python


with open("a.txt", "w", encoding="utf-8") as f:
    f.write("内容\n")

with open("a.txt", "r", encoding="utf-8") as f:
    for line in f:
        print(line.strip())
三种模式："r" 读 / "w" 写（清空）/ "a" 追加

异常
python


try:
    ...
except ValueError:
    ...
导入
python


import requests                    # 导入整个工具箱
from config import API_KEY         # 从文件里导入某个变量
JSON
python


json.dump(数据, f, ensure_ascii=False)   # 存
json.load(f)                             # 取
三、符号（必须背，用错就报错）
符号	意思	记法
=	赋值	放进去
==	判断相等	问一句
!=	不等于
>= <=	大于等于 / 小于等于
:	冒号，后面缩进	管下文的才用
#	注释	给人看的
"..."	文字	文字加引号，数字不加
%	取余数	5 % 2 = 1
+	相加 / 拼接文字
+=	加上去再存回	total += 1
\n	换行
[]	列表 / 索引 / 取值
{}	字典
()	函数调用	不写括号函数不执行
