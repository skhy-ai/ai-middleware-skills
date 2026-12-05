# Probe Design Patterns

1. **Text / Tool-Use Probes**: Validate JSON schema adherence, refusal accuracy, and exact tool arguments.
2. **Vision Probes**: Pair image fixtures with structured extraction assertions (OCR/table/UI state) rather than open-ended descriptions.
3. **Multi-Turn Probes**: Test 3–5 turn conversations with a mid-conversation constraint change to catch instruction drift.
4. **LLM-as-a-Judge**: Pin judge temperature to `0.0`, require chain-of-thought justification before the integer score, and calibrate against 5 human-labeled anchor examples.
