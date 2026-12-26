---
name: supabase-auth-email-migration
license: AGPL-3.0
description: >-
  Audit Supabase/Postgres SQL migrations for zero-downtime expand/contract
  safety and Row-Level Security (RLS), verify Auth email templates and redirect
  URLs, and align frontend CSP connect-src directives.
---

# Supabase Migrations, RLS & Auth Email Hardening

## Overview

Prevents destructive schema drops, missing RLS policies, broken auth email redirects, and CSP `connect-src` blocks in Supabase-backed apps.

## Workflow

1. **Audit SQL Migrations (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/supabase_migration_client.py" audit --migrations-dir supabase/migrations
   ```
   Flags unguarded `DROP TABLE` / `DROP COLUMN`, `CREATE TABLE` without `ENABLE ROW LEVEL SECURITY`, and hardcoded service-role JWTs.
2. **Auth Email & CSP Alignment**:
   - Verify `Site URL` and `Redirect URLs` in Supabase Auth match your canonical production/staging origins.
   - Ensure frontend CSP `connect-src` includes `https://<project-ref>.supabase.co` and `wss://<project-ref>.supabase.co` (see `references/rls_and_auth_checklist.md`).
3. **Verify**: Test RLS policies with both `anon` and `authenticated` roles before deploying.
