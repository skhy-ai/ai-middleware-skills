---
name: docs-hub-and-pdf-viewer
license: AGPL-3.0
description: >-
  Build and audit searchable documentation portals, ADR hubs, and clickable
  PDF deep-link viewers (#page=N). Scans Markdown/HTML docs for broken relative
  file links and missing targets.
---

# Documentation Hub & Clickable PDF Viewer

## Overview

Keeps repository documentation, ADRs, and embedded PDF viewers navigable with zero broken relative links.

## Workflow

1. **Audit Internal Markdown Links (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/docs_link_client.py" audit --repo . --output .build/docs-links.json
   ```
   Flags relative `[label](path)` links in `.md` files whose target file does not exist on disk.
2. **Clickable PDF Deep-Links**:
   - Format PDF links with `#page=<N>` fragments (`[Spec p.4](/docs/spec.pdf#page=4)`) and ensure the viewer preserves hash fragments on route navigation (see `references/pdf_deeplink_and_docs_ux.md`).
3. **Verify**: Run `docs_link_client.py audit` after reorganizing docs or moving ADRs.
