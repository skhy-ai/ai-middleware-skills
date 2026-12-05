# QSAR & ADMET Screening Checklist

- **Lipinski Rule of 5**: `MW <= 500`, `cLogP <= 5`, `HBD <= 5`, `HBA <= 10` (<= 1 violation typical for oral drugs).
- **Veber Rules**: `TPSA <= 140 A^2`, `Rotatable Bonds <= 10`.
- **CNS MPO Target**: Prefer `MW <= 360`, `cLogP <= 3`, `TPSA 40-90`, `HBD <= 1` for BBB penetration.
- **Validation**: Always report scaffold-split metrics (`R^2`, `RMSE`, `ROC-AUC`) and applicability domain.
