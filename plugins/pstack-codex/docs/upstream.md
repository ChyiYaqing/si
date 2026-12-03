# Upstream maintenance

The source commit and version are recorded in [upstream.json](../patches/upstream.json). The renderer copies the licensed skill tree and guide, converts skill invocation and explicit-only metadata, then applies the semantic Codex overlay. The plugin manifest, TOML roles, and lifecycle and history tools live outside that overlay.

```sh
python3 scripts/sync-upstream.py --check
python3 scripts/sync-upstream.py --ref main --output /tmp/pstack-next
```

Use `--source /path/to/upstream/pstack` in place of `--ref` when you have a checkout or archive. A candidate is written only to a new directory. If an upstream edit conflicts with the overlay, rendering fails before publishing a candidate. The [upstream workflow](../.github/workflows/upstream.yml) validates the pinned package on pull requests and pushes to `main`. Scheduled and manual runs also render and upload an upstream review candidate.

## Adopt an update

1. Review the candidate against `skills/`, `docs/guide/` and `LICENSE`. Inspect new skills, scripts and permissions before using them. Resolve conflicts in the Codex workflows.
2. Update `patches/upstream.json` to the reviewed commit and version and update the plugin manifest version. Render the unpatched base from that same commit with `--base-output /tmp/pstack-base`.
3. To refresh the overlay after editing the bundled workflows, compare the unpatched base with the package:

   ```sh
   python3 scripts/refresh-overlay.py /tmp/pstack-base
   python3 scripts/sync-upstream.py --check
   scripts/validate.sh --require-codex
   ```

4. Review and publish the new package through the team's normal release workflow. Apply it locally with `./update.sh`.
