# test_email_text.py
import os

import requests
from dotenv import load_dotenv


load_dotenv()

api_key = os.getenv("RESEND_API_KEY")

if not api_key:
    raise RuntimeError("找不到 RESEND_API_KEY，請確認它已寫入 .env。")

# 顯示名稱寫在 < > 前方；實際寄件地址必須屬於已驗證網域。
FROM_EMAIL = "ChessOracle <noreply@test1.chessoracle-plus-stockfish.date>"
TO_EMAIL = "klouis0202@gmail.com"
CC_EMAIL = "klouis0202+cc@gmail.com"
BCC_EMAIL = "klouis0202+bcc@gmail.com"

params = {
    # 寄信顯示名稱
    "from": FROM_EMAIL,
    "to": [TO_EMAIL],
    "subject": "[測試] 純文字 Email",
    "text": (
        "這是一封純文字 Email。\n\n"
        "請確認：\n"
        "1. 寄件者顯示名稱\n"
        "2. CC 收件者可見\n"
        "3. BCC 收件者收到信，但不會出現在其他收件者名單\n"
    ),
    # 副本與私密副本
    "cc": [CC_EMAIL],
    "bcc": [BCC_EMAIL],
}

response = requests.post(
    "https://api.resend.com/emails",
    headers={"Authorization": f"Bearer {api_key}"},
    json=params,
    timeout=20,
)

if not response.ok:
    raise RuntimeError(f"Resend 寄信失敗：{response.status_code} {response.text}")

email = response.json()
print(f"寄信成功，Email ID: {email['id']}")
