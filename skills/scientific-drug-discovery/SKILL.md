---
name: scientific-drug-discovery
license: AGPL-3.0
description: >-
  Tool-agnostic molecular QSAR and drug discovery workflow: SMILES curation,
  Lipinski Rule-of-5 / Veber ADMET screening, scaffold splitting, and candidate
  ranking with RDKit or standalone descriptor checks.
---

# Scientific Drug Discovery (QSAR & ADMET)

## Overview

Provides a reproducible molecular screening and QSAR pipeline usable with RDKit, DeepChem, or standalone descriptor tables.

## Workflow

1. **Lipinski & Veber Gate (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/lipinski_check.py" check --mw 340 --clogp 2.8 --hbd 2 --hba 5 --tpsa 72 --rotbonds 4
   ```
   Flags violations against Lipinski Ro5 (`MW <= 500`, `cLogP <= 5`, `HBD <= 5`, `HBA <= 10`) and Veber oral bioavailability (`TPSA <= 140`, `RotBonds <= 10`).
2. **QSAR & Series Curation**:
   - Canonicalize SMILES, strip salts, remove duplicates, and apply Bemis-Murcko scaffold splits (avoid random splits that leak congeneric series).
   - Check PAINS/Brenk alerts before advancing hits (see `references/qsar_admet_checklist.md`).
3. **Optional AI Middleware Integration**:
   ```bash
   aimiddleware chat --skill scientific-drug-discovery --prompt "Screen candidate SMILES for Lipinski Ro5 and QSAR ranking"
   ```
