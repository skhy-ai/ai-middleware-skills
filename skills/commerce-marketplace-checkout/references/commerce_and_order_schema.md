# Commerce & Order Schema Reference

- **Product Invariants**: `sku` (unique), `name`, `price >= 0`, `currency`, `image` (non-empty path/URL), `category`.
- **Preset Bridging**: Every configurator preset (`preset_id`) must map to an existing `sku` or `components[]` list of valid `sku`s.
- **Order State Machine**: `draft -> pending_payment | quote_requested -> confirmed -> fulfilled | cancelled`.
