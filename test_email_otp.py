# test_email_otp.py
import os
import secrets

import requests
from dotenv import load_dotenv


load_dotenv()

api_key = os.getenv("RESEND_API_KEY")

if not api_key:
    raise RuntimeError("找不到 RESEND_API_KEY，請確認它已寫入 .env。")

FROM_EMAIL = "ChessOracle <noreply@test1.chessoracle-plus-stockfish.date>"
TO_EMAIL = "klouis0202@gmail.com"

# 僅供寄信版面測試；真正 OTP 還需要資料庫保存、到期時間與驗證流程。
otp_code = f"{secrets.randbelow(1_000_000):06d}"

params = {
    "from": FROM_EMAIL,
    "to": [TO_EMAIL],
    "subject": "你的 NTPU 驗證碼",
    # 純文字備援版本
    "text": (
        f"你的驗證碼是：{otp_code}\n\n"
        "此驗證碼將在 10 分鐘後失效。若不是你本人操作，請忽略這封信。"
    ),
    # HTML 版本
    "html": f"""
    <!doctype html>
    <html lang="zh-Hant">
      <body style="margin:0;padding:0;background:#f4f7fb;font-family:Arial,'Noto Sans TC',sans-serif;color:#1f2937;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f4f7fb;padding:32px 16px;">
          <tr>
            <td align="center">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:560px;background:#ffffff;border-radius:16px;overflow:hidden;">
                <tr>
                  <td style="background:#1d4ed8;padding:24px 32px;color:#ffffff;">
                    <div style="font-size:20px;font-weight:700;">NTPU 第十一週</div>
                    <div style="font-size:14px;margin-top:6px;opacity:.9;">帳號安全驗證</div>
                  </td>
                </tr>
                <tr>
                  <td style="padding:32px;">
                    <h1 style="margin:0 0 16px;font-size:24px;">你的驗證碼</h1>
                    <p style="margin:0 0 24px;line-height:1.7;">我們收到一項需要驗證的操作。請在畫面中輸入以下六位數驗證碼：</p>
                    <div style="margin:0 0 24px;padding:20px;text-align:center;background:#eff6ff;border:1px solid #bfdbfe;border-radius:12px;">
                      <span style="font-size:32px;letter-spacing:8px;font-weight:700;color:#1d4ed8;">{otp_code}</span>
                    </div>
                    <p style="margin:0 0 12px;line-height:1.7;">此驗證碼將在 <strong>10 分鐘後失效</strong>。</p>
                    <p style="margin:0;color:#6b7280;font-size:14px;line-height:1.7;">若不是你本人操作，請忽略這封信；請勿將驗證碼提供給其他人。</p>
                  </td>
                </tr>
                <tr>
                  <td style="padding:20px 32px;background:#f9fafb;color:#6b7280;font-size:12px;">這是一封系統自動寄出的測試信，請勿直接回覆。</td>
                </tr>
              </table>
            </td>
          </tr>
        </table>
      </body>
    </html>
    """,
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
print(f"本次測試 OTP：{otp_code}")
