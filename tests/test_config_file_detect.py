"""配置文件拖进窗口即导入：按后缀认类型、旧 .json 按内容认、对不上的不导入。"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import settings as settings_module
from api.app import create_app
from core import diagnostics, tm_manager
from core.config_file_detect import (
    CONFIG_SUFFIX_KINDS,
    ERROR_MISMATCH,
    ERROR_NOT_CONFIG,
    ERROR_UNREADABLE,
    KIND_DOCUMENT,
    KIND_MODEL,
    KIND_TM_FULL,
    KIND_TM_PAIR,
    detect_content_kind,
    inspect_config_file,
)

ROOT = Path(__file__).resolve().parents[1]


class SuffixTableTest(unittest.TestCase):
    def test_ui_table_matches_backend(self) -> None:
        """界面先按这张表把配置文件从拖入的路径里挑出来，两边必须一样。"""
        source = (ROOT / "ui" / "src" / "config-drop.ts").read_text(encoding="utf-8")
        block = re.search(r"CONFIG_SUFFIX_KINDS[^=]*=\s*\{(.*?)\};", source, re.S)
        assert block is not None
        ui_table = dict(re.findall(r"(\w+):\s*\"(\w+)\"", block.group(1)))
        self.assertEqual(ui_table, CONFIG_SUFFIX_KINDS)

    def test_exports_use_the_new_suffixes(self) -> None:
        """每种导出的默认文件名都用自己的后缀，拖回来才认得出。"""
        ui = ROOT / "ui" / "src" / "views"
        models = (ui / "settings-models.ts").read_text(encoding="utf-8")
        settings = (ui / "settings.ts").read_text(encoding="utf-8")
        library = (ui / "library.ts").read_text(encoding="utf-8")
        self.assertEqual(models.count('saveJsonFile("translator-model-config.xltcfg"'), 2)
        self.assertIn('saveJsonFile("translator-document-config.xltparams"', models)
        self.assertIn('saveJsonFile("translator-prompt-config.xltprompt"', settings)
        self.assertIn('saveJsonFile("translator-tm-full.xltmem"', library)
        self.assertIn("translator-tm-${tmLangPair()}.${format}", library)
        # 单个语言对：Translator 格式拖回来认得出；JSON、CSV 保留给别的软件用。
        for fmt in ("xltpair", "json", "csv"):
            self.assertIn(f'exportTm("{fmt}")', library)
        for text in (models, settings, library):
            self.assertNotRegex(text, r'saveJsonFile\(\s*[`"]translator-[^`"]*\.json')


class ContentKindTest(unittest.TestCase):
    def test_kinds(self) -> None:
        self.assertEqual(detect_content_kind({"type": "translator_model_config", "version": 3}), KIND_MODEL)
        self.assertEqual(detect_content_kind({"type": "translator_document_config", "version": 5}), KIND_DOCUMENT)
        self.assertEqual(detect_content_kind({"format_version": "tm-full-v1", "entries": []}), KIND_TM_FULL)
        self.assertEqual(
            detect_content_kind({"lang_pair": "zh-en", "entries": [{"source_text": "a", "target_text": "b"}]}),
            KIND_TM_PAIR,
        )

    def test_not_ours(self) -> None:
        for payload in (
            [],
            "text",
            {},
            {"type": "something_else"},
            {"entries": []},
            {"entries": [{"source": "a", "target": "b"}]},
            {"hello": "world"},
        ):
            self.assertEqual(detect_content_kind(payload), "", payload)


class InspectApiTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for patcher in (
            patch.multiple(
                settings_module,
                APP_DATA_DIR=self.root / "app-data",
                SETTINGS_PATH=self.root / "app-data" / "settings.json",
                KEYS_PATH=self.root / "app-data" / "keys.json",
            ),
            patch.object(tm_manager, "DB_PATH", self.root / "app-data" / "tm.db"),
            patch.object(diagnostics, "DIAGNOSTIC_RECORDS_DIR", self.root / "diag"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = TestClient(create_app())
        self.drop = self.root / "拖入"
        self.drop.mkdir()

    def _write(self, name: str, payload: object) -> str:
        path = self.drop / name
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(path)

    def _get(self, path: str) -> dict:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def _inspect(self, *paths: str) -> list[dict]:
        response = self.client.post("/api/config-files/inspect", json={"paths": list(paths)})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["items"]

    def _seed(self) -> None:
        response = self.client.put(
            "/api/keys/custom_openai",
            json={"api_key": "sk-MINE", "base_url": "https://mine.example/v1"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        response = self.client.put(
            "/api/models/roles/translation",
            json={"mode": "cloud", "provider": "custom_openai", "model": "mine-model", "base_url": "https://mine.example/v1"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        response = self.client.post(
            "/api/tm/entries",
            json={"lang_pair": "zh-en", "source_text": "配置", "target_text": "settings"},
        )
        self.assertIn(response.status_code, (200, 201), response.text)

    def test_every_export_is_recognized_by_its_suffix_and_previews(self) -> None:
        """真实导出的五种文件存成新后缀，拖进来认得出、内容原样带回，各自的预览接口都收。"""
        self._seed()
        plain_model = self._get("/api/model-config/export")["document"]
        sealed_model = self._get(
            "/api/model-config/export?include_api_key=true&confirm_sensitive=true&valid_days=30"
        )["document"]
        document = self._get("/api/document-config/export")
        tm_full = self._get("/api/tm/export/full")
        tm_pair = self._get("/api/tm/export?lang_pair=zh-en")
        self.assertTrue(tm_pair["entries"], tm_pair)
        files = {
            "plain.xltcfg": (plain_model, KIND_MODEL),
            "sealed.xltcfg": (sealed_model, KIND_MODEL),
            # 文件名随便改，只看后缀和内容。
            "随便起的名字.XLTPARAMS": (document, KIND_DOCUMENT),
            "prompts.xltprompt": ({**document, "document": {"excel_custom_prompt": "x"}}, KIND_DOCUMENT),
            "backup.xltmem": (tm_full, KIND_TM_FULL),
            "pair.xltpair": (tm_pair, KIND_TM_PAIR),
        }
        items = self._inspect(*(self._write(name, payload) for name, (payload, _) in files.items()))
        for item, (name, (payload, kind)) in zip(items, files.items()):
            self.assertEqual(item["name"], name)
            self.assertEqual(item["error"], "", item)
            self.assertEqual(item["kind"], kind, name)
            self.assertEqual(item["payload"], payload, name)
        by_name = {item["name"]: item for item in items}
        sealed = self.client.post("/api/model-config/import/preview", json=by_name["sealed.xltcfg"]["payload"])
        self.assertEqual(sealed.status_code, 200, sealed.text)
        self.assertEqual(sealed.json()["seal_status"], "unsealed")
        plain = self.client.post("/api/model-config/import/preview", json=by_name["plain.xltcfg"]["payload"])
        self.assertEqual(plain.status_code, 200, plain.text)
        params = self.client.post("/api/document-config/import/preview", json=by_name["随便起的名字.XLTPARAMS"]["payload"])
        self.assertEqual(params.status_code, 200, params.text)

    def test_legacy_json_is_recognized_by_content(self) -> None:
        document = self._get("/api/document-config/export")
        model = self._get("/api/model-config/export")["document"]
        # 名字故意起反：只看内容，不看文件名。
        items = self._inspect(
            self._write("translator-model-config.json", document),
            self._write("translator-document-config.json", model),
        )
        self.assertEqual([item["kind"] for item in items], [KIND_DOCUMENT, KIND_MODEL])
        self.assertEqual([item["error"] for item in items], ["", ""])

    def test_json_that_is_not_ours(self) -> None:
        other = self.drop / "package.json"
        other.write_text('{"name": "demo"}', encoding="utf-8")
        broken = self.drop / "notes.json"
        broken.write_text("这不是 JSON", encoding="utf-8")
        items = self._inspect(str(other), str(broken))
        self.assertEqual([item["error"] for item in items], [ERROR_NOT_CONFIG, ERROR_NOT_CONFIG])
        self.assertTrue(all(item["payload"] is None for item in items))

    def test_suffix_and_content_disagree(self) -> None:
        model = self._get("/api/model-config/export")["document"]
        [item] = self._inspect(self._write("model.xltparams", model))
        self.assertEqual(item["error"], ERROR_MISMATCH)
        self.assertEqual((item["expected"], item["kind"]), (KIND_DOCUMENT, KIND_MODEL))
        self.assertIsNone(item["payload"])

    def test_damaged_or_missing_file(self) -> None:
        damaged = self.drop / "cut.xltcfg"
        damaged.write_text('{"type": "translator_model_config", "conn', encoding="utf-8")
        foreign = self.drop / "x.xltmem"
        foreign.write_text('{"hello": 1}', encoding="utf-8")
        items = self._inspect(str(damaged), str(self.drop / "gone.xltpair"), str(foreign))
        self.assertEqual([item["error"] for item in items], [ERROR_UNREADABLE, ERROR_UNREADABLE, ERROR_NOT_CONFIG])

    def test_bom_and_utf16(self) -> None:
        payload = {"type": "translator_document_config", "version": 5, "document": {}}
        bom = self.drop / "bom.xltparams"
        bom.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload).encode("utf-8"))
        wide = self.drop / "wide.json"
        wide.write_text(json.dumps(payload), encoding="utf-16")
        self.assertEqual(inspect_config_file(str(bom)).kind, KIND_DOCUMENT)
        self.assertEqual(inspect_config_file(str(wide)).kind, KIND_DOCUMENT)


if __name__ == "__main__":
    unittest.main()
