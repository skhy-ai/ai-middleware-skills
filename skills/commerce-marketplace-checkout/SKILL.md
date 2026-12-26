---
name: commerce-marketplace-checkout
license: AGPL-3.0
description: >-
  Audit and build e-commerce catalogs, preset-to-SKU configurator bridges,
  multi-location order pipelines, and checkout/quote form validation without
  broken product references or stale pricing.
---

# Commerce, Marketplace & Order Pipeline

## Overview

Prevents broken SKU/preset links, missing product metadata, and inconsistent multi-location order states in storefronts and configurators.

## Workflow

1. **Audit Product Catalog & Preset Parity (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/catalog_parity_client.py" check --catalog products.json --presets presets.json
   ```
   Verifies every product has a unique `sku`, positive `price`, non-empty `image`, and every preset references a valid `sku`.
2. **Order & Multi-Location Integrity**:
   - Validate line-item quantities (`>= 1`), currency codes (`ISO 4217`), and `order_locations` foreign keys before persisting orders (see `references/commerce_and_order_schema.md`).
   - Recalculate totals server-side; never trust client-submitted line totals.
3. **Verify**: Run `catalog_parity_client.py` in CI whenever catalog JSON or configurator presets change.
