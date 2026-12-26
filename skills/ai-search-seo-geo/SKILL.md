---
name: ai-search-seo-geo
license: AGPL-3.0
description: >-
  Audit and optimize web repositories for traditional SEO and AI search/GEO
  discovery (GPTBot, PerplexityBot, ClaudeBot, Google-Extended, OAI-SearchBot).
  Checks robots.txt, sitemap.xml, llms.txt, JSON-LD structured data, canonical
  URLs, OpenGraph tags, and stale/legacy domain references.
---

# AI Search, SEO & GEO Discovery

## Overview

Audits any static site or frontend web app (Vite, Next.js, Astro, plain HTML) for both classic search engine indexing and Generative Engine Optimization (GEO / AI answer engines).

## Workflow

1. **Run the Automated Audit**:
   ```powershell
   python "<skill_dir>/scripts/seo_geo_client.py" audit --repo . --output .build/seo-audit.json
   ```
   Optional: pass `--stale-domains old-domain.com,staging.example.com` to flag leftover legacy URLs.
2. **Inspect Findings**:
   - **AI Crawler Access (`robots.txt`)**: Ensure `GPTBot`, `OAI-SearchBot`, `PerplexityBot`, `ClaudeBot`, and `Google-Extended` are explicitly allowed (unless intentionally gated) and `Sitemap:` points to the canonical domain.
   - **LLM-Readable Index (`llms.txt`)**: Generate or update `public/llms.txt` using `templates/llms.txt.tmpl` or:
     ```powershell
     python "<skill_dir>/scripts/seo_geo_client.py" generate-llms --name "App Name" --url "https://example.com" --summary "One-line summary" --output public/llms.txt
     ```
   - **Structured Data & Meta**: Ensure every public HTML entry has `<link rel="canonical">`, `<meta name="description">`, OpenGraph (`og:title`, `og:description`, `og:url`), and valid `<script type="application/ld+json">`.
   - **Sitemap (`sitemap.xml`)**: Verify all `<loc>` entries use the canonical HTTPS origin and no stale/dev domains remain.
3. **Verify**: Re-run `seo_geo_client.py audit` and confirm `errors == 0`.
