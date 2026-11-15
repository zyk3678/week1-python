import requests
from config import API_KEY,BASE_URL,MODEL
url=BASE_URL + "/chat/completions"
headers={"Authorization": "Bearer " + API_KEY}
messages = [
    {"role": "system", "content": "你是一个耐心的编程老师，回答控制在三句话以内，多用生活比喻。"}
]
while True:
    question=input("你:")
    if question == "清空":
        messages = [
            {"role": "system", "content": "你是一个耐心的编程老师，回答控制在三句话以内，多用生活比喻。"}
        ]
        print("（对话已清空）")
        continue
    if question=="退出":
        break

    messages.append({"role": "user", "content": question})

    data={
        "model":MODEL,
        "messages":messages,
    }
    r=requests.post(url, headers=headers, json=data, timeout=60)
    reply=r.json()["choices"][0]["message"]["content"]


    messages.append({"role": "assistant", "content": reply})
    print("AI:",reply)
    print()
