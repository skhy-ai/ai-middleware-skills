# Git History Cleanup & Push Recovery

## Common Failure Modes
1. **HTTP 408 / Unexpected Disconnect on `git push`**: Usually caused by multi-hundred-MB or multi-GB build artifacts committed in an earlier unpushed commit, even if deleted in a later commit.
2. **GitHub 100 MB File Limit (`GH001`)**: Any single blob >= 100 MB anywhere in `base..HEAD` will be rejected unless tracked via Git LFS.
3. **Secret / Key Leaks**: `.key`, `.vault`, `.env`, or PEM headers (`-----BEGIN ... PRIVATE KEY-----`) committed to history.
4. **Multi-GB `.git/objects` & `.git/lfs/objects` Bloat**: Caused by uncollected loose/unreachable objects after resets/rebases (`packs: 0`) and stale LFS object caches retained across old release worktrees or branches.

## Safe Recovery Checklist
- Never run `git push --force` on shared branches (`main`) without team coordination.
- `git reset --soft <base>` + `git restore --staged <path>` keeps all local files intact on disk while removing them from the index and unpushed history.
- Use `repo_sanitize.py audit` and `cleanup --execute --prune-now` to reclaim unreachable loose objects and stale LFS caches without rewriting commit history.
- Always run `repo_sanitize.py scan` after cleanup to verify `oversized_blobs` and `secret_hits` are both empty.
