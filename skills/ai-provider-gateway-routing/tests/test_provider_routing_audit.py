from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from provider_routing_audit import audit_routing_config


def test_valid_routing_passes():
    res = audit_routing_config({
        "models": [
            {"id": "gpt-4o-mini", "provider": "openai", "timeout_s": 30, "fallback_id": "local-llama"},
            {"id": "local-llama", "provider": "ollama", "timeout_s": 60},
        ]
    })
    assert res["valid"] is True


def test_flags_deprecated_without_replacement_and_bad_fallback():
    res = audit_routing_config({
        "models": [
            {"id": "old-model", "provider": "openai", "deprecated": True, "fallback_id": "missing"}
        ]
    })
    assert res["valid"] is False
    assert len(res["errors"]) == 2
