"""Temporary (this PR only): size and SHA-256 of the language packs at every download source."""
import hashlib
import sys

import httpx

NAMES = ["korean_PP-OCRv5_rec_mobile.onnx", "cyrillic_PP-OCRv5_rec_mobile.onnx", "arabic_PP-OCRv5_rec_mobile.onnx"]
HOSTS = ["https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/",
         "https://huggingface.co/RapidAI/RapidOCR/resolve/main/",
         "https://huggingface.co/RapidAI/RapidOCR/resolve/v3.10.0/"]
for name in NAMES:
    for host in HOSTS:
        url = host + "onnx/PP-OCRv5/rec/" + name
        try:
            r = httpx.get(url, follow_redirects=True, timeout=120)
            print(name, host, r.status_code, len(r.content), hashlib.sha256(r.content).hexdigest(), flush=True)
        except Exception as exc:  # noqa: BLE001
            print(name, host, "ERROR", exc, flush=True)
sys.exit(0)
