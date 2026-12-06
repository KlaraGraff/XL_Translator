"""测试共用的设置。

全文审校（工作包 4，内部开关 full_review）在应用里默认开：任务末尾先给模型做一次小测验，再按窗口
发审校请求。以前写的流程测试用假引擎、按请求次数断言，审校请求会打乱它们的计数，而且和它们要测的
东西无关。所以测试里默认关掉，专测审校的用例（tests/test_full_review*.py）自己打开。
"""

from __future__ import annotations

import os
import sys

os.environ.setdefault("TRANSLATOR_SWITCH_FULL_REVIEW", "0")


# Windows 上开着的文件删不掉：用例结束、TemporaryDirectory 清理时，任务日志（app.log）的
# 写入句柄还挂在 logging 上，没被回收的 sqlite 连接还占着 tm.db，整个用例就报 WinError 32。
# 这是测试自己收尾的问题（应用运行时数据目录不会被删），所以在这里统一处理：清理失败时先关掉
# 指向这个目录的任务日志、回收一遍垃圾，再删一次。Linux / macOS 上第一次就删得掉，不受影响。
if sys.platform == "win32":
    import gc
    import tempfile

    _original_rmtree = tempfile.TemporaryDirectory._rmtree

    def _release_files_under(name: str) -> None:
        from core import task_logger

        installed = getattr(task_logger, "_installed_log_path", None)
        root = os.path.normcase(os.path.abspath(name))
        if installed is not None and os.path.normcase(os.path.abspath(installed)).startswith(root + os.sep):
            task_logger._remove_file_handlers()
        gc.collect()

    def _rmtree_releasing_open_files(cls, name, *args, **kwargs):
        try:
            return _original_rmtree.__func__(cls, name, *args, **kwargs)
        except PermissionError:
            _release_files_under(name)
            return _original_rmtree.__func__(cls, name, *args, **kwargs)

    tempfile.TemporaryDirectory._rmtree = classmethod(_rmtree_releasing_open_files)
