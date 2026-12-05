# Electron Security & API Parity Reference

## BrowserWindow Hardening
- `contextIsolation: true`
- `nodeIntegration: false`
- `sandbox: true`
- Validate every IPC channel name and payload in `main.ts` (`ipcMain.handle`).
- Restrict `webContents.setWindowOpenHandler` to `https:` allowlisted URLs via `shell.openExternal`.

## API Parity Matrix
For each backend domain (Auth/Vault, Models, Tasks, Credentials, Health):
1. `GET` list/detail -> UI state + empty/error banner
2. `POST` create -> form validation + optimistic/refetch update
3. `PATCH/PUT` update -> immediate state sync
4. `DELETE` remove -> confirmation + cleanup
