{
  "schema_version": 2,
  "status": "completed_with_issues",
  "run_id": "run-20261205-205034-c8bbab85",
  "pipeline_options": {
    "source_lang": "en",
    "target_lang": "zh",
    "skip_target_language": true,
    "keep_work_dxf": false,
    "include_block_text": true,
    "max_text_length": 12000,
    "verify_roundtrip": true,
    "scan_replacement_chars": true,
    "check_entity_counts": true,
    "scan_residual": true,
    "copy_related_files": false,
    "fit_layout": true,
    "fit_default_scale": 1.0,
    "fit_min_scale": 0.4,
    "locked_blocks": [],
    "locked_layers": [],
    "display_mode": "translation",
    "translation_font": "compatible",
    "output_version": "source",
    "outside_order": [
      "below",
      "right",
      "left",
      "above"
    ],
    "shrink_source": true
  },
  "output_dir": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/floor_plan_en_dxf/floor_plan_en_dxf_翻译输出_20261205_205033",
  "translated_dir": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/floor_plan_en_dxf/floor_plan_en_dxf_翻译输出_20261205_205033",
  "publication_dir": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/floor_plan_en_dxf/floor_plan_en_dxf_翻译输出_20261205_205033",
  "review_dir": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/app-data/logs/process/1796503834215147000-cad-3dddf20f25be40f29deeef602ce93e17/.cad-review",
  "checkpoint_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/app-data/logs/process/1796503834215147000-cad-3dddf20f25be40f29deeef602ce93e17/.cad-checkpoint.json",
  "files": [
    {
      "name": "floor_plan_en.dxf",
      "file_id": "4d767b8d85ed24218b8a17b9b511f7d7c1979a5d1a86276668dea94c1616f6d6",
      "source_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/floor_plan_en_dxf/floor_plan_en.dxf",
      "output_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/floor_plan_en_dxf/floor_plan_en_dxf_翻译输出_20261205_205033/floor_plan_en_简体中文.dxf",
      "work_dxf": "/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/xl-cad-jtu71v6k/floor_plan_en_translated.dxf",
      "manifest_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/app-data/logs/process/1796503834215147000-cad-3dddf20f25be40f29deeef602ce93e17/floor_plan_en_简体中文.dxf.manifest.json",
      "report_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/app-data/logs/process/1796503834215147000-cad-3dddf20f25be40f29deeef602ce93e17/floor_plan_en_简体中文.dxf.report.json",
      "summary_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/app-data/logs/process/1796503834215147000-cad-3dddf20f25be40f29deeef602ce93e17/floor_plan_en_简体中文.dxf.summary.md",
      "work_evidence_dir": "",
      "status": "needs_review",
      "stats": {
        "candidate_entities": 147,
        "changed": 51,
        "kept_units": 62,
        "memory_hits": 0,
        "glossary_hits": 0,
        "ai_translated": 58,
        "untranslated": 0,
        "replacement_characters": 0,
        "residual_foreign_text_count": 2,
        "unsupported_entities": 0,
        "unknown_entity_count": 0,
        "layout_fitted": 0,
        "layout_unresolved": 0,
        "content_lost": 0,
        "term_not_applied": 0
      },
      "unresolved": []
    }
  ],
  "issues": [
    {
      "file": "floor_plan_en.dxf",
      "type": "model_review_accepted",
      "severity": "resolved",
      "count": 2,
      "problem": "2 处未通过自动检查，经复查意思一致，已采用",
      "sources": [
        {
          "source": "FM A1021",
          "translation": "FM A1021",
          "reason": "FM A1021 是型号或代号，按惯例原样保留即可，程序提示属于误判。"
        },
        {
          "source": "FM B1021",
          "translation": "FM B1021",
          "reason": "FM B1021 是型号或代号，按惯例原样保留即可，程序提示属于误判。"
        }
      ]
    },
    {
      "file": "floor_plan_en.dxf",
      "severity": "needs_review",
      "reason": "residual_foreign_text",
      "count": 2,
      "problem": "有 2 处译文中仍夹有未翻译的原文"
    }
  ],
  "report": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/app-data/logs/process/1796503834215147000-cad-3dddf20f25be40f29deeef602ce93e17/report.json",
  "manifest": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-uhad2eha/app-data/logs/process/1796503834215147000-cad-3dddf20f25be40f29deeef602ce93e17/manifest.json"
}