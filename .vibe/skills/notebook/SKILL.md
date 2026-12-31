---
name: notebook
description: Create or update a marimo analysis notebook using Altair.
user-invocable: true
argument-hint: '<analysis>'
---

> Originally an OpenCode slash command, ported to a Vibe skill. Agent pinning (`agent: build`)
> and the OpenCode permission system do not carry over; this runs as the current
> session's agent under Vibe's approval prompts. `$ARGUMENTS` below means any text
> the user typed after the command name in their invoking message.

Build or update the notebook for: $ARGUMENTS

Load `marimo-build-notebook`. For an explicitly approved live interactive session, also load `marimo-pair`; never start a server or execute cells without approval. Keep all charts in Altair and all output under root ignored `analysis/`; do not stage or commit this workspace. No automatic independent review applies to these local drafts; state that status in the result.

Validate source statically using the installed project tools. Do not start a server, execute remote queries, install dependencies or export data merely because the notebook was requested. Return file paths and precise validation/execution status.
