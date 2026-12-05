"""Office 文件（.xlsx、.pptx 等 OPC 包）的 zip 读写：只重写改动过的部件。

Excel 文本框与单元格（``core/xlsx_patcher.py``、``core/xlsx_embedded_text.py``）和
PPT（``core/pptx_text.py``）共用：打开包、按部件名读写、保存时没改过的条目按原字节照抄，
所以用户文件里应用不认识的内容（宏、扩展数据、嵌入对象）一个字节都不会变。
"""

from __future__ import annotations

import os
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lxml import etree


class PackageVerificationError(ValueError):
    """保存后核对没通过：输出包里某个部件和预期不一致。"""

    def __init__(self, part: str, kind: str = "Office"):
        self.part = part
        super().__init__(f"生成的 {kind} 文件核对未通过（{part} 与预期不一致），为避免输出损坏的文件，本次未写出。")


class OpcPackage:
    """打开 Office 文件的 zip 包，记录改写/新增/删除，保存时其余条目原字节照抄。"""

    #: 核对没通过时报给用户的文件类型名。
    kind = "Office"

    def __init__(self, path: Path):
        self._path = Path(path)
        self._zip = zipfile.ZipFile(self._path, "r")
        self._infos = {info.filename: info for info in self._zip.infolist()}
        self._order = [info.filename for info in self._zip.infolist()]
        self._overrides: dict[str, bytes] = {}
        self._added: list[str] = []
        self._removed: set[str] = set()

    def __enter__(self) -> OpcPackage:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def names(self) -> list[str]:
        """包里现有的部件名（按原顺序，新增的在后）。"""
        return [name for name in (*self._order, *self._added) if name not in self._removed]

    def has(self, name: str) -> bool:
        if name in self._removed:
            return False
        return name in self._overrides or name in self._infos

    def read(self, name: str) -> bytes | None:
        if name in self._overrides:
            return self._overrides[name]
        if name in self._removed or name not in self._infos:
            return None
        return self._zip.read(name)

    def write(self, name: str, data: bytes) -> None:
        self._removed.discard(name)
        if name not in self._infos and name not in self._overrides:
            self._added.append(name)
        self._overrides[name] = data

    def remove(self, name: str) -> None:
        self._overrides.pop(name, None)
        if name in self._added:
            self._added.remove(name)
        self._removed.add(name)

    def close(self) -> None:
        self._zip.close()

    def save(self) -> None:
        """把包写到临时文件再整体替换，避免半成品覆盖原文件。"""
        temp_path = self._path.with_name(self._path.name + ".patching")
        try:
            with zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as target:
                for name in self._order:
                    if name in self._removed:
                        continue
                    source_info = self._infos[name]
                    if name in self._overrides:
                        target.writestr(
                            clone_zipinfo(source_info), self._overrides[name]
                        )
                    else:
                        target.writestr(
                            clone_zipinfo(source_info), self._zip.read(name)
                        )
                for name in self._added:
                    if name in self._removed:
                        continue
                    target.writestr(
                        zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)),
                        self._overrides[name],
                        zipfile.ZIP_DEFLATED,
                    )
            self._verify_saved(temp_path)
        except BaseException:
            # 半成品 zip 不能留在磁盘上，它和成品同名只差一个后缀。
            temp_path.unlink(missing_ok=True)
            raise
        self._zip.close()
        os.replace(temp_path, self._path)

    def _verify_saved(self, temp_path: Path) -> None:
        """保存后核对：包能重新打开，没改的部件和原文件逐字节一样（比 CRC 和长度），
        改过的 XML 部件能正常解析。不对就不替换输出，并报出是哪个部件。"""
        expected = [name for name in self._order if name not in self._removed]
        expected += [name for name in self._added if name not in self._removed]
        try:
            with zipfile.ZipFile(temp_path, "r") as saved:
                entries = saved.infolist()
                infos = {info.filename: info for info in entries}
                missing = [name for name in expected if name not in infos]
                if missing or len(entries) != len(expected):
                    raise PackageVerificationError(missing[0] if missing else "（文件目录）", self.kind)
                for name in expected:
                    info = infos[name]
                    if name not in self._overrides:
                        source = self._infos[name]
                        if (info.CRC, info.file_size) != (source.CRC, source.file_size):
                            raise PackageVerificationError(name, self.kind)
                    elif name.lower().endswith((".xml", ".rels", ".vml")):
                        try:
                            # huge_tree：真实工作簿的 sheetData 可能远超 lxml 默认的文本节点上限。
                            etree.fromstring(saved.read(name), parser=etree.XMLParser(huge_tree=True))
                        except etree.XMLSyntaxError as exc:
                            raise PackageVerificationError(name, self.kind) from exc
        except zipfile.BadZipFile as exc:
            raise PackageVerificationError("（整个文件）", self.kind) from exc


def clone_zipinfo(source: zipfile.ZipInfo) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(source.filename, date_time=source.date_time)
    info.compress_type = source.compress_type
    info.external_attr = source.external_attr
    info.internal_attr = source.internal_attr
    info.create_system = source.create_system
    return info


def resolve_part(base_part: str, target: str) -> str:
    """把关系里的相对 Target 解析成包内绝对部件名（不带前导斜杠）。"""
    target = str(target or "")
    if target.startswith("/"):
        return target[1:]
    base_dir = os.path.dirname(base_part)
    return os.path.normpath(os.path.join(base_dir, target)).replace(os.sep, "/")


def relative_part(base_part: str, target_part: str) -> str:
    base_dir = os.path.dirname(base_part) or "."
    return os.path.relpath(target_part, base_dir).replace(os.sep, "/")


def rels_path(part: str) -> str:
    directory, name = os.path.split(part)
    return f"{directory}/_rels/{name}.rels" if directory else f"_rels/{name}.rels"


def parse_part(data: bytes):
    return etree.fromstring(data, parser=etree.XMLParser(huge_tree=True, remove_blank_text=False))


@dataclass
class PartRel:
    """部件关系文件里的一条关系：内部关系的 ``target`` 已解析成包内部件名。"""

    id: str
    type: str
    target: str
    external: bool


class OpcParts:
    """按部件名读一个打开的包：关系、解析好的 XML 根（都缓存）。

    PPT 的演示文稿（``core/pptx_text._Deck``）和 Excel、Word 里的图表、SmartArt
    （``core/office_graphics.py``）共用：图表和 SmartArt 的取字、写回只用这几样。
    """

    def __init__(self, package: OpcPackage) -> None:
        self.package = package
        self._roots: dict[str, Any] = {}
        self._rels: dict[str, list[PartRel]] = {}

    def broken(self, part: str, exc: Exception) -> Exception:
        """部件 XML 坏了时抛的错误（子类换成给用户看的一句话）。"""
        return ValueError(f"{part} 无法解析：{exc}")

    def rels(self, part: str) -> list[PartRel]:
        if part in self._rels:
            return self._rels[part]
        data = self.package.read(rels_path(part) if part else "_rels/.rels")
        found: list[PartRel] = []
        if data:
            try:
                root = parse_part(data)
            except etree.XMLSyntaxError:
                root = None
            for item in root if root is not None else ():
                if not isinstance(item.tag, str) or etree.QName(item).localname != "Relationship":
                    continue
                external = str(item.get("TargetMode") or "") == "External"
                target = str(item.get("Target") or "")
                found.append(
                    PartRel(
                        id=str(item.get("Id") or ""),
                        type=str(item.get("Type") or ""),
                        target=target if external else resolve_part(part, target),
                        external=external,
                    )
                )
        self._rels[part] = found
        return found

    def related(self, part: str, rel_type: str) -> list[str]:
        return [rel.target for rel in self.rels(part) if rel.type == rel_type and not rel.external]

    def root(self, part: str) -> Any:
        if part not in self._roots:
            data = self.package.read(part)
            try:
                self._roots[part] = parse_part(data) if data else None
            except etree.XMLSyntaxError as exc:
                raise self.broken(part, exc) from exc
        return self._roots[part]


__all__ = [
    "OpcPackage",
    "OpcParts",
    "PackageVerificationError",
    "PartRel",
    "clone_zipinfo",
    "parse_part",
    "relative_part",
    "rels_path",
    "resolve_part",
]
