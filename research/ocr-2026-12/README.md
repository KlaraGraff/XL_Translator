# OCR 组件调研（2026-12，临时）

只在调研分支上，不进 main、不进应用。用自己写的公开样张（9 种语言 × 文字页、扫描件、图纸、图纸扫描件）
比较各 OCR 引擎的准确率和速度。.github/workflows/ocr-research.yml 在 GitHub 的 Linux、macOS、Windows
机器上跑（只读权限），结果以 annotations 和 artifacts 返回。

- make_samples.py：生成样张和标准答案
- bench.py：跑一个引擎（PP-OCRv6 走应用里真实的识别代码 core/pdf_vector/cjk_ocr.py）
- score.py：整行读对率
