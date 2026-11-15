import requests                        # 空1：上网工具箱的名字

from config import API_KEY, BASE_URL, MODEL

url = BASE_URL + "chat/completions"           # 空2：聊天接口的路径

headers = {
    "Authorization": "bearer " + API_KEY,    # 空3：那个固定词（后面有空格）
}

data = {
    "model": MODEL,                  # 空4：从 config 拿的变量名
    "messages": [
        {"role": "user", "content": "你好，你是谁？"}   # 空5：用户这个角色叫什么
    ],
}

r = requests.post(url, headers=headers, json=data, timeout=60)   # 空6：提交用哪个方法

print(r.json()["choices"][0]["/details"]["content"])   # 空7：消息这个键叫什么