# Supabase RLS, Auth Email & CSP Checklist

- **RLS Default-Deny**: Every `public.*` table must run `ALTER TABLE ... ENABLE ROW LEVEL SECURITY;` with explicit `SELECT/INSERT/UPDATE/DELETE` policies.
- **Auth Email Templates**: Use `{{ .ConfirmationURL }}` / `{{ .SiteURL }}` variables and avoid hardcoding legacy domains in custom SMTP templates.
- **CSP `connect-src`**: Allow `https://*.supabase.co` and `wss://*.supabase.co` (or exact project ref) so Auth/Realtime do not fail silently in browsers or Electron.
