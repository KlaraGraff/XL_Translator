{
  "schema_version": 2,
  "status": "completed_with_issues",
  "run_id": "run-20261203-225754-1f29646f",
  "pipeline_options": {
    "source_lang": "zh",
    "target_lang": "fr",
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
    "fit_default_scale": 0.7,
    "fit_min_scale": 0.4,
    "locked_blocks": [],
    "locked_layers": [],
    "display_mode": "translation",
    "translation_font": "compatible",
    "output_version": "source"
  },
  "output_dir": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/floor_plan_dxf/floor_plan_dxf_翻译输出_20261203_225753",
  "translated_dir": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/floor_plan_dxf/floor_plan_dxf_翻译输出_20261203_225753",
  "publication_dir": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/floor_plan_dxf/floor_plan_dxf_翻译输出_20261203_225753",
  "review_dir": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/app-data/logs/process/1796338674194977000-cad-3db6e4ce2d31426c991c20a21c95a350/.cad-review",
  "checkpoint_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/app-data/logs/process/1796338674194977000-cad-3db6e4ce2d31426c991c20a21c95a350/.cad-checkpoint.json",
  "files": [
    {
      "name": "floor_plan.dxf",
      "file_id": "64440c986e51a47355240f87b5c8e6e7bf9f5416a829bd1e96ee2632ce14da56",
      "source_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/floor_plan_dxf/floor_plan.dxf",
      "output_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/floor_plan_dxf/floor_plan_dxf_翻译输出_20261203_225753/floor_plan_法文.dxf",
      "work_dxf": "/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/xl-cad-e4_kgw1i/floor_plan_translated.dxf",
      "manifest_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/app-data/logs/process/1796338674194977000-cad-3db6e4ce2d31426c991c20a21c95a350/floor_plan_法文.dxf.manifest.json",
      "report_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/app-data/logs/process/1796338674194977000-cad-3db6e4ce2d31426c991c20a21c95a350/floor_plan_法文.dxf.report.json",
      "summary_path": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/app-data/logs/process/1796338674194977000-cad-3db6e4ce2d31426c991c20a21c95a350/floor_plan_法文.dxf.summary.md",
      "work_evidence_dir": "",
      "status": "needs_review",
      "stats": {
        "candidate_entities": 147,
        "changed": 56,
        "kept_units": 1,
        "memory_hits": 1,
        "glossary_hits": 0,
        "ai_translated": 45,
        "untranslated": 0,
        "replacement_characters": 0,
        "residual_foreign_text_count": 1,
        "unsupported_entities": 0,
        "unknown_entity_count": 0,
        "layout_fitted": 28,
        "layout_unresolved": 0,
        "term_not_applied": 0
      },
      "unresolved": []
    }
  ],
  "issues": [
    {
      "file": "floor_plan.dxf",
      "type": "model_review_accepted",
      "severity": "resolved",
      "count": 1,
      "problem": "1 处未通过自动检查，经复查意思一致，已采用",
      "sources": [
        {
          "source": "建施-03",
          "translation": "建施-03",
          "reason": "“建施-03”是图号中的代号，按惯例原样保留即可，程序提示是误判。"
        }
      ]
    },
    {
      "file": "floor_plan.dxf",
      "severity": "needs_review",
      "reason": "residual_foreign_text",
      "count": 1,
      "problem": "有 1 处译文中仍夹有未翻译的原文"
    }
  ],
  "report": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/app-data/logs/process/1796338674194977000-cad-3db6e4ce2d31426c991c20a21c95a350/report.json",
  "manifest": "/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/readme-samples-vq7lmf31/app-data/logs/process/1796338674194977000-cad-3db6e4ce2d31426c991c20a21c95a350/manifest.json"
}