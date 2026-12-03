### Worktree and simulator cleanup

1. Record `df -h /`. Run `scripts/worktree-audit.sh -b <base-ref> <repo-path>` to see Git worktrees, sizes, merge status, tracked and untracked work, branches and PR state. The audit stays read-only.
2. Check the actual active and pinned sessions and other users of the candidate directory. The audit marks session use as unknown unless a scoped session record was provided. Unknown requires an independent check before removal.
3. Keep worktrees with uncommitted user work, an open PR, an active session or an unverified branch. Confirm the requested cleanup scope, including ignored or untracked files that could be lost.
4. Remove confirmed clean paths with `git worktree remove <path>`. Handle force removal, simulators and cached or user data only under the user's authorization for those specific paths.
5. Re-list worktrees and report the observed disk change, the deleted paths and why any path was held.
