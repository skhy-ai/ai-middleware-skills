import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from seo_geo_audit import audit_repo, generate_llms_txt


def test_audit_passes_clean_site(tmp_path: Path):
    pub = tmp_path / "public"
    pub.mkdir()
    (pub / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nUser-agent: GPTBot\nAllow: /\n"
        "User-agent: OAI-SearchBot\nAllow: /\nUser-agent: PerplexityBot\nAllow: /\n"
        "User-agent: ClaudeBot\nAllow: /\nUser-agent: Google-Extended\nAllow: /\n"
        "Sitemap: https://example.com/sitemap.xml\n",
        encoding="utf-8",
    )
    (pub / "sitemap.xml").write_text("<urlset></urlset>", encoding="utf-8")
    (pub / "llms.txt").write_text(generate_llms_txt("Demo", "https://example.com", "Test"), encoding="utf-8")
    (tmp_path / "index.html").write_text(
        '<html><head><link rel="canonical" href="https://example.com/">'
        '<meta name="description" content="Demo">'
        '<script type="application/ld+json">{"@context":"https://schema.org"}</script></head></html>',
        encoding="utf-8",
    )
    report = audit_repo(tmp_path)
    assert report["summary"]["errors"] == 0
    assert report["summary"]["warnings"] == 0


def test_audit_flags_stale_domain_and_bad_jsonld(tmp_path: Path):
    (tmp_path / "index.html").write_text(
        '<html><head><script type="application/ld+json">{bad json}</script></head>'
        '<body>https://old.example.com</body></html>',
        encoding="utf-8",
    )
    report = audit_repo(tmp_path, stale_domains=["old.example.com"])
    checks = {f["check"] for f in report["findings"]}
    assert "stale-domain" in checks
    assert "json-ld" in checks
    assert report["summary"]["errors"] >= 2
