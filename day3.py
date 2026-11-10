for i in range(1,6):
    print(i)

total=0
for i in range(1,101):
    total=total+i
    print(total)

n=1
while n<=10:
    print(n)
    n=n+1
answer=7
guess=0
while guess !=answer:
    guess=int(input("猜一个 1-10 的数字："))
    if guess>answer:
        print("大了")
    elif guess<answer:
        print("小了")
    else:
        print("猜对了")
