"""测试共用的设置。

全文审校（工作包 4，内部开关 full_review）在应用里默认开：任务末尾先给模型做一次小测验，再按窗口
发审校请求。以前写的流程测试用假引擎、按请求次数断言，审校请求会打乱它们的计数，而且和它们要测的
东西无关。所以测试里默认关掉，专测审校的用例（tests/test_full_review*.py）自己打开。
"""

from __future__ import annotations

import os

os.environ.setdefault("TRANSLATOR_SWITCH_FULL_REVIEW", "0")
