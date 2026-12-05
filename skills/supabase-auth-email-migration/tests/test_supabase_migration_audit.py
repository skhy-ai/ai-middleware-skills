from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from supabase_migration_audit import audit_migrations


def test_flags_missing_rls_and_destructive_drop(tmp_path: Path):
    (tmp_path / "001_init.sql").write_text("CREATE TABLE items (id int); DROP COLUMN old_col;", encoding="utf-8")
    res = audit_migrations(tmp_path)
    assert res["valid"] is True
    assert len(res["findings"]) == 2


def test_clean_rls_migration_has_no_findings(tmp_path: Path):
    (tmp_path / "001_init.sql").write_text(
        "CREATE TABLE items (id int);\nALTER TABLE items ENABLE ROW LEVEL SECURITY;",
        encoding="utf-8",
    )
    res = audit_migrations(tmp_path)
    assert res["findings"] == []
