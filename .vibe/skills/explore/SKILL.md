---
name: explore
description: Investigate data and produce a marimo notebook with Altair charts.
user-invocable: true
argument-hint: '<question>'
---

> Originally an OpenCode slash command, ported to a Vibe skill. Agent pinning (`agent: build`)
> and the OpenCode permission system do not carry over; this runs as the current
> session's agent under Vibe's approval prompts. `$ARGUMENTS` below means any text
> the user typed after the command name in their invoking message.
>
> The MotherDuck MCP server is NOT configured in this Vibe setup. If Guide or
> catalog tools are unavailable, report that limitation instead of inventing
> context.

Investigate: $ARGUMENTS

Load `motherduck-explore-data`, then `marimo-build-notebook` for substantive analysis. Use marimo `.py` notebooks and Altair for every chart. Write only to root `analysis/`, which is Git-ignored personal scratch space. Do not stage or commit these files. This quick path has no automatic independent review; report that status explicitly.

Retrieve relevant Guides and verify catalog names before approved MotherDuck MCP queries. Use an approved bounded snapshot by default; a live notebook connection needs separate approval under `data-access.md`. Report unexecuted queries or missing dependencies honestly. Record durable Guide candidates for later Engineer review without publishing them. Promotion into tracked source requires an approved Engineer change.
