"""翻译请求的采样温度（细则第十一节 Q6，实验 E5，工作包 3b）。

以前请求里不带温度，用服务商的默认值，同一句话每次翻的可能不一样。固定一个较低的温度，
同一份文件两次翻出来更一致。服务商不认这个参数（只能思考的模型常这样）就按现有的参数协商
去掉重发并记住（core.text_transport）。

由内部开关 ``sampling_temperature`` 控制，尺子量过之前默认关。实验 E5 用环境变量
``TRANSLATOR_TEMPERATURE=<0-2>`` 直接指定温度（开关关着也生效），量「默认 / 0.2 / 0」。
只用于翻译用途的模型（审校、清洗等其他用途不带）。
"""

from __future__ import annotations

import os

from core.internal_switches import SAMPLING_TEMPERATURE, is_enabled

TEMPERATURE_ENV = "TRANSLATOR_TEMPERATURE"
# 开关打开时用的温度【初始值，E5 定】
DEFAULT_TEMPERATURE = 0.2


def translation_temperature() -> float | None:
    """翻译请求要带的温度；None 表示不带（用服务商默认）。"""
    raw = str(os.environ.get(TEMPERATURE_ENV, "") or "").strip()
    if raw:
        try:
            value = float(raw)
        except ValueError:
            value = -1.0
        if 0.0 <= value <= 2.0:
            return value
    return DEFAULT_TEMPERATURE if is_enabled(SAMPLING_TEMPERATURE) else None
