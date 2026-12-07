"""Check the running Django application from inside the web container."""

import os
from urllib.error import URLError
from urllib.request import Request, urlopen


def main():
    host = os.environ["DJANGO_ALLOWED_HOSTS"].split(",")[0]
    request = Request("http://127.0.0.1:8000/healthz/", headers={"Host": host})
    try:
        with urlopen(request, timeout=3) as response:
            return 0 if response.status == 200 else 1
    except (URLError, TimeoutError):
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
