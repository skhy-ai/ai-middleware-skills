---
name: scientific-drug-discovery
description: >-
  Molecular QSAR modeling, SMILES validation, Lipinski/ADMET descriptor
  screening, and candidate ranking via AI Middleware pipelines and RDKit/DeepChem.
---

# Scientific Drug Discovery & Molecular QSAR

Use this skill for offline or sovereign cheminformatics workflows inside AI Middleware: SMILES canonicalization, physicochemical descriptors (MW, cLogP, TPSA, HBD/HBA), PAINS filtering, and QSAR scoring.

## AI Middleware Integration

```bash
# Attach this skill to an Intelligence Hub chat session
aimiddleware chat --skill scientific-drug-discovery --prompt "Screen candidate SMILES for BBB permeability and Lipinski compliance"

# Inspect tactical domain cluster
aimiddleware skills domains
```

## Capabilities
- SMILES sanitization and 2D/3D conformer checks
- ADMET / CNS MPO property scoring
- Batch candidate ranking with reproducible JSON output
