"""Run local open-model extraction on a synthetic invoice OCR fixture."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from llm_field_extractor import OllamaChatClient, parse_grounded_extraction


def run_smoke(model: str, base_url: str, fixture: Path):
    text = fixture.read_text(encoding="utf-8")
    source_hash = hashlib.sha256(fixture.read_bytes()).hexdigest()
    client = OllamaChatClient(model, base_url=base_url)
    raw = client.complete(text)
    result = {
        "model": model,
        "fixture": str(fixture),
        "source_sha256": source_hash,
        "raw_response": raw,
        "accepted_fields": [],
        "grounding_error": None,
    }
    try:
        fields = parse_grounded_extraction(
            raw, ocr_text=text, source_sha256=source_hash,
            document_id="synthetic-invoice-001",
            document_type="commercial_invoice", page=1,
            extractor=f"ollama:{model}",
        )
        result["accepted_fields"] = fields
    except (ValueError, RuntimeError) as exc:
        result["grounding_error"] = {
            "type": type(exc).__name__, "message": str(exc),
        }
    result["accepted_field_count"] = len(result["accepted_fields"])
    result["scope"] = "synthetic OCR fixture only; no operational documents were sent"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen2.5:1.5b")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--fixture", type=Path, default=Path("examples/synthetic_invoice_ocr.txt"))
    parser.add_argument("--output", type=Path, default=Path("results/llm_extraction_smoke.json"))
    parser.add_argument("--min-fields", type=int, default=1)
    args = parser.parse_args()
    result = run_smoke(args.model, args.base_url, args.fixture)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "model": result["model"],
        "accepted_field_count": result["accepted_field_count"],
        "grounding_error": result["grounding_error"],
        "raw_response_preview": result["raw_response"][:500],
    }, indent=2, ensure_ascii=False))
    if result["accepted_field_count"] < args.min_fields:
        raise SystemExit("minimum grounded field count was not met")


if __name__ == "__main__":
    main()
