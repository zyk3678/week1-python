scores=[]
for i in range(5):
    s=int(input("输入一个成绩"))
    scores.append(s)

print("你输入的成绩",scores)
print("最高分",max(scores))
print("最低分",min(scores))
print("平均分",sum(scores)/len(scores))