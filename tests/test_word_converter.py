from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse
from urllib.request import url2pathname

from docx import Document

from core import word_converter
from core.word_converter import (
    WordConversionError,
    convert_doc_to_docx,
)


class WordConverterTests(unittest.TestCase):
    def test_doc_conversion_falls_back_only_after_explicit_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_path = root / "source.doc"
            converted_path = root / "converted.docx"
            source_path.write_bytes(b"legacy word payload")
            self._build_docx(converted_path)

            def _missing_word(_path):
                raise WordConversionError("Word missing")

            with (
                patch.dict(
                    convert_doc_to_docx.__globals__,
                    {
                        "convert_with_native_word": _missing_word,
                        "convert_with_libreoffice": lambda _path: converted_path,
                    },
                ),
                patch.object(
                    convert_doc_to_docx.__globals__["platform"],
                    "system",
                    return_value="Windows",
                ),
            ):
                with self.assertRaises(WordConversionError):
                    convert_doc_to_docx(
                        source_path,
                        prefer_native_word=True,
                        allow_compatibility_fallback=False,
                    )
                result = convert_doc_to_docx(
                    source_path,
                    prefer_native_word=True,
                    allow_compatibility_fallback=True,
                )

            self.assertEqual(result.path, converted_path)
            self.assertEqual(result.method, "LibreOffice")
            self.assertIn("Word missing", result.fallback_messages[0])

    def test_doc_conversion_can_skip_native_word(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_path = root / "source.doc"
            converted_path = root / "converted.docx"
            source_path.write_bytes(b"legacy word payload")
            self._build_docx(converted_path)

            native_calls = []

            def _native_word(_path):
                native_calls.append(_path)
                return converted_path

            with (
                patch.dict(
                    convert_doc_to_docx.__globals__,
                    {
                        "convert_with_native_word": _native_word,
                        "convert_with_libreoffice": lambda _path: converted_path,
                    },
                ),
                patch.object(
                    convert_doc_to_docx.__globals__["platform"],
                    "system",
                    return_value="Windows",
                ),
            ):
                result = convert_doc_to_docx(
                    source_path,
                    prefer_native_word=False,
                    allow_compatibility_fallback=True,
                )

            self.assertEqual(result.method, "LibreOffice")
            self.assertEqual(native_calls, [])

    def test_libreoffice_convert_to_uses_isolated_user_profile(self) -> None:
        """``--convert-to`` 必须带一份独立的 ``-env:UserInstallation``。

        两个 soffice 进程不能共享用户配置目录：用户开着 LibreOffice 图形界面时，
        headless 转换会静默失败。同一文件里的 UNO 编号路径、xls_converter、
        ppt_converter 都已经是这个做法，只有这里的 ``--convert-to`` 漏了。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_path = root / "source.doc"
            source_path.write_bytes(b"legacy word payload")

            commands: list[list[str]] = []
            profiles: list[Path] = []

            def _fake_run(command, **_kwargs):
                commands.append([str(part) for part in command])
                profile_args = [
                    part for part in command if part.startswith("-env:UserInstallation=")
                ]
                # 没有配置隔离时也照常「转换成功」，好让断言报出真正的原因。
                if profile_args:
                    profile = Path(url2pathname(urlparse(profile_args[0].split("=", 1)[1]).path))
                    profiles.append(profile)
                    # 隔离出来的配置目录必须先被建出来，soffice 才肯用它。
                    self.assertTrue(profile.is_dir(), f"临时配置目录不存在：{profile}")
                outdir = Path(command[command.index("--outdir") + 1])
                (outdir / f"{source_path.stem}.docx").write_bytes(b"PK\x03\x04 fake docx")
                return type("Completed", (), {"returncode": 0, "stdout": "", "stderr": ""})()

            # 连续转两次：每次都该拿到自己的一份配置，而不是复用上一份。
            with (
                patch.object(word_converter, "_find_soffice", return_value=root / "soffice"),
                patch.object(word_converter, "_run_command", side_effect=_fake_run),
            ):
                for _ in range(2):
                    word_converter.convert_with_libreoffice(source_path)

        self.assertEqual(len(commands), 2)
        for command in commands:
            self.assertTrue(
                any(part.startswith("-env:UserInstallation=") for part in command),
                f"缺少配置隔离：{command}",
            )
            self.assertIn("--convert-to", command)
        # 每次转换用的是自己新建的临时目录，用完整棵树都删掉。
        self.assertIn("word_translator_lo_", str(profiles[0]))
        self.assertNotEqual(profiles[0].parent, profiles[1].parent, "两次转换复用了同一份配置目录")
        # 临时配置目录属于这次转换，用完必须删掉，不能堆在临时目录里。
        for profile in profiles:
            self.assertFalse(profile.exists(), f"临时配置目录没有清理：{profile}")
    def test_doc_conversion_failure_leaves_no_half_written_docx(self) -> None:
        """转换器落了盘、产物又没过校验时，那份半成品必须当场删掉。

        每个策略都是「先写文件、再 _validate_docx」：校验不过就走下一个策略，
        而这份已经写出来的 docx 没有任何调用方拿得到它的路径——不在这里删，
        它就会一直留在系统临时目录里，和原文档同量级。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            work = root / "tmp"
            work.mkdir()
            source_path = root / "legacy.doc"
            source_path.write_bytes(b"\xd0\xcf\x11\xe0 fake legacy doc")

            def _broken_strategy(doc_path: Path) -> Path:
                output_path = word_converter._get_temp_docx_path(Path(doc_path))
                output_path.write_bytes(b"not a real docx")
                return output_path

            with (
                patch("tempfile.gettempdir", return_value=str(work)),
                patch.dict(
                    convert_doc_to_docx.__globals__,
                    {
                        "convert_with_native_word": _broken_strategy,
                        "convert_with_libreoffice": _broken_strategy,
                        "convert_with_textutil": _broken_strategy,
                    },
                ),
            ):
                with self.assertRaises(WordConversionError):
                    convert_doc_to_docx(
                        source_path,
                        prefer_native_word=True,
                        allow_compatibility_fallback=True,
                    )

            leftovers = sorted((work / "word_translator_temp").glob("*.docx"))
            self.assertEqual(
                leftovers, [], f"失败的转换留下了半成品 docx：{leftovers}"
            )

    @staticmethod
    def _build_docx(path: Path) -> None:
        doc = Document()
        doc.add_paragraph("项目名称：测试工程")
        doc.save(str(path))


if __name__ == "__main__":
    unittest.main(verbosity=2)
