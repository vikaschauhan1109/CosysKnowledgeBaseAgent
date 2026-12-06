import os
import requests
from dotenv import load_dotenv

load_dotenv()

url = os.getenv("API_URL")
api_key = os.getenv("API_KEY")
model = os.getenv("MODEL_NAME")

headers = {
    "Content-Type": "application/json",
    "X-API-KEY": api_key
}

payload = {
    "model": model,
    "messages": [
        {
            "role": "user",
            "content": "Hello"
        }
    ]
}

response = requests.post(
    url,
    headers=headers,
    json=payload,
    timeout=60
)

print("Status Code:", response.status_code)
print("Response:")
print(response.text)