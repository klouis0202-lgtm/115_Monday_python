# upload_file_to_r2.py
import mimetypes
import os
from pathlib import Path
from uuid import uuid4

import boto3
from dotenv import load_dotenv


load_dotenv()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"缺少環境變數：{name}")
    return value


def main() -> None:
    account_id = require_env("R2_ACCOUNT_ID")
    bucket_name = require_env("R2_BUCKET_NAME")
    access_key_id = require_env("R2_ACCESS_KEY_ID")
    secret_access_key = require_env("R2_SECRET_ACCESS_KEY")

    raw_path = input("請貼上要上傳的檔案完整路徑：").strip()
    file_path = Path(raw_path).expanduser()

    if not file_path.is_file():
        raise FileNotFoundError(f"找不到檔案：{file_path}")

    endpoint_url = f"https://{account_id}.r2.cloudflarestorage.com"
    content_type, _ = mimetypes.guess_type(file_path.name)
    object_key = f"manual-uploads/{uuid4().hex}-{file_path.name}"

    r2 = boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name="auto",
    )

    extra_args = {"ContentType": content_type} if content_type else None
    r2.upload_file(
        Filename=str(file_path),
        Bucket=bucket_name,
        Key=object_key,
        ExtraArgs=extra_args,
    )

    print("上傳成功。")
    print(f"bucket：{bucket_name}")
    print(f"object key：{object_key}")


if __name__ == "__main__":
    main()
