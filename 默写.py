import requests
from config import API_KEY, BASE_URL,MODEL
url=BASE_URL + "/chat/completions"
headers = {"Authorization" : "Bearer " + API_KEY}
data={
    "model": MODEL,
    "messages":[{"role":"user","content":"问题"}]}
r=requests.post(url,headers=headers, json=data,timeout=60)
print(r.json()["choices"][0]["message"]["content"])

