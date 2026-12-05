# Adapter & Fallback Routing Patterns

- **Healthcheck Gate**: Probe `/models` or lightweight `max_tokens=1` ping on startup and cache health with a short TTL (30–60s).
- **Deprecation Handling**: Never silently swap a user-pinned model without logging/returning `x-model-fallback` or UI notice.
- **Circuit Breaker**: Open circuit after 3 consecutive `5xx`/timeout errors; route to fallback tier (`local -> free/cheap -> frontier`).
