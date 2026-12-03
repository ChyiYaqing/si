---
name: make-bot-ui
description: >-
  Use when building a custom UI (page, dashboard, buttons) that should wake a
  Grok Bot over a webhook, when the user must provide a webhook sender key, or
  when exposing that UI on Tailscale.
---

# Make a bot UI

Turn an existing agent workflow into a small, single-purpose interface. Capture the user's inputs, the workflow's authorization needs, and what result the person must see. Reuse the project's web stack.

1. Define a narrow run contract with explicit inputs, a run identifier, status and a result. Start with a local fake for repeatable verification.
2. Use an existing, authorized backend or the documented Codex SDK when the user already has a suitable execution environment. Keep any provider credentials on that backend. A regular Codex session by itself supplies no public workflow URL.
3. Build the form or inbox for the approved inputs. Show validation, queued or running state, successful output and recoverable failure. Preserve the form state if a run fails.
4. Run a start-to-result check on the real UI using a safe fixture and the configured backend or the local fake. Inspect actual requests and UI state. Document which backend the check exercised.
5. Deliver local start commands and the evidence. A separately requested deployment uses the user's chosen hosting and authentication setup.

See [Codex SDK](https://developers.openai.com/codex/sdk) for the supported execution interface.
