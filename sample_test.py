import requests
from dotenv import load_dotenv
import os

load_dotenv()

url = os.getenv("API_URL")
key = os.getenv("API_KEY")

headers = {
    "Content-Type": "application/json",
    "X-API-KEY": key
}

payload = {
    "model": "llama-3-1-8b",
    "messages": [
        {
            "role": "user",
            "content": "Hello"
        }
    ]
}

print("URL:", url)
print("Payload:", payload)

r = requests.post(
    url,
    headers=headers,
    json=payload,
    timeout=60
)

print("Status:", r.status_code)
print("Headers:", r.headers)
print("Body:", r.text)