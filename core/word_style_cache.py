"""Word 样式查询的查找表（翻译升级细则 3.2，工作包 1.2）。

python-docx 每查一次「这一段用的是哪个样式」都把 styles.xml 里的全部样式过一遍
（``CT_Styles.get_by_id`` 用 xpath、``default_for`` 逐个比），一份 3,000 段的文档一次
任务要查十几万次，读写阶段九成多的时间花在这上面。这里把查过的结果记下来：

- ``CT_Styles.get_by_id`` / ``default_for``：每个 ``w:styles`` 元素一张表，键是样式编号 /
  样式类型，值就是原函数的返回值（同一个元素对象），所以样式的内容（字体、编号、段落
  格式）照常实时读，改了内容不用作废。
- ``DocumentPart.get_style``：每个文档一张表，省掉每次顺着关系表找样式部件的开销。

什么时候作废（「改样式表」只有这几种，内容改动不影响查找结果）：

- 加或删 ``w:style``、插入 ``w:docDefaults`` 等：表里记着 ``w:styles`` 的子元素个数，
  个数一变整张表重建。
- 改样式编号、类型、「默认」标记：python-docx 的这几个写入口和 ``add_style_of_type``、
  ``delete`` 都包了一层，调用后所有表作废（全局代数加一）。
- 绕过 python-docx 直接改这三个属性的代码，改完要调用 :func:`invalidate_word_style_cache`。
  仓库里现在没有这样的代码，``tests/test_word_style_cache.py`` 有一条检查守着。

两个线程同时查：建表、填表都在锁里，查到的是同一个结果；不加锁也只会多算一次，不会
算错。文档没有样式表或者查找出错，照原函数走（原函数怎么报错就怎么报错）。

开关：内部开关，用户看不到。默认值见 :data:`DEFAULT_ENABLED`；环境变量
``TRANSLATOR_WORD_STYLE_CACHE=0/1`` 可以临时关掉或打开，出问题时用来回退。
"""

from __future__ import annotations

import os
import threading
import weakref
from typing import Any

DEFAULT_ENABLED = True
"""细则 13.1：证明有效后默认开。2026-12-02 证明：29 份合成文档（双语 / 仅译文、自动编号样张、
样式继承链、样式带编号、缺失样式）开关两种跑法输出逐字节相同；3,000 段文档本地读写 43 秒 → 9 秒。"""

_ENV_NAME = "TRANSLATOR_WORD_STYLE_CACHE"

_lock = threading.RLock()
_generation = 0
_override: bool | None = None
_installed = False

# 键都是弱引用：文档关掉、元素被回收，表跟着没了，不会把整份文档留在内存里。
_styles_tables: weakref.WeakKeyDictionary[Any, _StylesTable] = weakref.WeakKeyDictionary()
_document_tables: weakref.WeakKeyDictionary[Any, _DocumentTable] = weakref.WeakKeyDictionary()

_MISSING = object()


class _StylesTable:
    __slots__ = ("generation", "child_count", "by_id", "defaults")

    def __init__(self, generation: int, child_count: int) -> None:
        self.generation = generation
        self.child_count = child_count
        self.by_id: dict[str, Any] = {}
        self.defaults: dict[Any, Any] = {}


class _DocumentTable:
    __slots__ = ("generation", "styles_element", "child_count", "styles")

    def __init__(self, generation: int, styles_element: Any, child_count: int) -> None:
        self.generation = generation
        self.styles_element = styles_element
        self.child_count = child_count
        self.styles: dict[tuple[Any, Any], Any] = {}


def word_style_cache_enabled() -> bool:
    if _override is not None:
        return _override
    value = os.environ.get(_ENV_NAME, "").strip().lower()
    if value in {"1", "true", "on", "yes"}:
        return True
    if value in {"0", "false", "off", "no"}:
        return False
    return DEFAULT_ENABLED


def set_word_style_cache_enabled(enabled: bool | None) -> None:
    """测试和对比用：True/False 强制开关，None 回到默认（环境变量、:data:`DEFAULT_ENABLED`）。"""
    global _override
    with _lock:
        _override = enabled
        _bump_generation()


def invalidate_word_style_cache() -> None:
    """改了样式编号、类型、「默认」标记之后调用（python-docx 自己的写入口已经会调）。"""
    with _lock:
        _bump_generation()


def _bump_generation() -> None:
    global _generation
    _generation += 1


def _styles_table(styles_element) -> _StylesTable:
    child_count = len(styles_element)
    table = _styles_tables.get(styles_element)
    if table is None or table.generation != _generation or table.child_count != child_count:
        table = _StylesTable(_generation, child_count)
        _styles_tables[styles_element] = table
    return table


def install_word_style_cache() -> None:
    """给 python-docx 装上查找表。重复调用无副作用；开关关着时照原函数走。"""
    global _installed
    with _lock:
        if _installed:
            return
        _patch_python_docx()
        _installed = True


def _patch_python_docx() -> None:
    from docx.oxml.styles import CT_Style, CT_Styles
    from docx.parts.document import DocumentPart
    from docx.styles.style import BaseStyle

    original_get_by_id = CT_Styles.get_by_id
    original_default_for = CT_Styles.default_for
    original_get_style = DocumentPart.get_style

    def get_by_id(self, styleId):
        if not word_style_cache_enabled():
            return original_get_by_id(self, styleId)
        with _lock:
            table = _styles_table(self)
            found = table.by_id.get(styleId, _MISSING)
            if found is _MISSING:
                found = original_get_by_id(self, styleId)
                table.by_id[styleId] = found
            return found

    def default_for(self, style_type):
        if not word_style_cache_enabled():
            return original_default_for(self, style_type)
        with _lock:
            table = _styles_table(self)
            found = table.defaults.get(style_type, _MISSING)
            if found is _MISSING:
                found = original_default_for(self, style_type)
                table.defaults[style_type] = found
            return found

    def get_style(self, style_id, style_type):
        if not word_style_cache_enabled():
            return original_get_style(self, style_id, style_type)
        with _lock:
            table = _document_tables.get(self)
            if table is not None and (
                table.generation != _generation or table.child_count != len(table.styles_element)
            ):
                table = None
            if table is None:
                # 第一次查时找样式部件（没有的话 python-docx 会建一个空的）
                styles_element = self._styles_part.element
                table = _DocumentTable(_generation, styles_element, len(styles_element))
                _document_tables[self] = table
            key = (style_id, style_type)
            found = table.styles.get(key, _MISSING)
            if found is _MISSING:
                found = original_get_style(self, style_id, style_type)
                table.styles[key] = found
            return found

    CT_Styles.get_by_id = get_by_id
    CT_Styles.default_for = default_for
    DocumentPart.get_style = get_style

    # 改样式表的入口：调用之后所有表作废
    def _invalidating(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            finally:
                invalidate_word_style_cache()

        wrapper.__name__ = getattr(func, "__name__", "wrapper")
        wrapper.__doc__ = getattr(func, "__doc__", None)
        return wrapper

    CT_Styles.add_style_of_type = _invalidating(CT_Styles.add_style_of_type)
    CT_Style.delete = _invalidating(CT_Style.delete)
    BaseStyle.delete = _invalidating(BaseStyle.delete)
    for owner, name in ((CT_Style, "styleId"), (CT_Style, "type"), (CT_Style, "default"), (BaseStyle, "style_id")):
        prop = owner.__dict__.get(name)
        if isinstance(prop, property) and prop.fset is not None:
            setattr(owner, name, property(prop.fget, _invalidating(prop.fset), prop.fdel, prop.__doc__))


__all__ = [
    "DEFAULT_ENABLED",
    "install_word_style_cache",
    "invalidate_word_style_cache",
    "set_word_style_cache_enabled",
    "word_style_cache_enabled",
]
