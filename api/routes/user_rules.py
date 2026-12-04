"""「我的规则」页的接口：读、存整个规则库，测试、范围检查，规则包导入导出（细则 10.8）。"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from core.user_rules import service
from core.user_rules.model import RuleError


class SaveRulesRequest(BaseModel):
    packs: list[dict[str, Any]] = Field(default_factory=list, max_length=200)


class TestRuleRequest(BaseModel):
    rule: dict[str, Any]
    sample: str = Field(default="", max_length=20000)


class RangeCheckRequest(BaseModel):
    rule: dict[str, Any]


class RulesDocumentRequest(BaseModel):
    document: dict[str, Any]


class ExportRulesRequest(BaseModel):
    pack_ids: list[str] = Field(default_factory=list, max_length=200)


def _rule_error(exc: RuleError) -> HTTPException:
    # detail 是一句话（界面直接显示）；出错的是哪条规则写在句首。
    message = f"「{exc.rule_name}」：{exc.message}" if exc.rule_name else exc.message
    return HTTPException(422, detail=message)


def register(app: FastAPI) -> None:
    """Register the user rule routes on ``app``."""

    @app.get("/api/user-rules")
    def get_user_rules() -> dict[str, Any]:
        return service.view()

    @app.put("/api/user-rules")
    def save_user_rules(request: SaveRulesRequest) -> dict[str, Any]:
        try:
            return service.save(request.packs)
        except RuleError as exc:
            raise _rule_error(exc) from exc

    @app.post("/api/user-rules/test")
    def test_user_rule(request: TestRuleRequest) -> dict[str, Any]:
        return service.test(request.rule, request.sample)

    @app.post("/api/user-rules/range-check")
    def range_check_user_rule(request: RangeCheckRequest) -> dict[str, Any]:
        try:
            return service.range_check(request.rule)
        except RuleError as exc:
            raise _rule_error(exc) from exc

    @app.post("/api/user-rules/export")
    def export_user_rules(request: ExportRulesRequest) -> dict[str, Any]:
        try:
            return service.export(request.pack_ids)
        except RuleError as exc:
            raise _rule_error(exc) from exc

    @app.post("/api/user-rules/import/preview")
    def preview_user_rules_import(request: RulesDocumentRequest) -> dict[str, Any]:
        return service.import_preview(request.document)

    @app.post("/api/user-rules/import")
    def import_user_rules(request: RulesDocumentRequest) -> dict[str, Any]:
        try:
            return service.import_packs(request.document)
        except RuleError as exc:
            raise _rule_error(exc) from exc
