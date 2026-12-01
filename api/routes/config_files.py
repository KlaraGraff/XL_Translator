"""拖进窗口的配置文件：读出内容、认出类型，界面据此弹对应的导入预览。"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import FastAPI

from api.schemas import InspectConfigFilesRequest


def register(app: FastAPI) -> None:
    """Register the config file routes on ``app``."""

    @app.post("/api/config-files/inspect")
    def inspect_config_files(request: InspectConfigFilesRequest) -> dict[str, Any]:
        """不写入任何东西：真正的导入仍走各自的预览和确认。"""
        from core.config_file_detect import inspect_config_file

        return {"items": [asdict(inspect_config_file(path)) for path in request.paths]}
