# Codex agent model upgrade

**1A status: applied locally; native defaults confirmed in a fresh normal chat.**
The implementation chat started before activation and still spawned native
agents on Sol 6.1 Low. In a new Astra 6.3 High chat, `worker`, `default` and
`explorer` each ran on Astra 6.3 Medium with separate contexts and no
overrides. Turn metadata confirmed the model and effort; thread settings
confirmed the Fast request. The four custom roles had already matched their
targets. The full suite passed before and after activation (115 tests);
both reviews found no defects.

Fresh Architect verification and comparative quality and elapsed-time
measurements remain open. [1B](#separate-requirement-enforce-read-only-review)
remains a separate experiment. Ordinary
Desktop review still inherits the developer's permissions. Automatic upgrades remain separate work.

Keep development quality and speed ahead of
credit savings. Keep Fast for interactive and autonomous work. Preserve separate
Architect and implementation conversations, independent review, and the current
rules for when to delegate. This is a model change, not a new orchestration layer.

## Target routing

| Role | Before 1A | Target | Speed |
| --- | --- | --- | --- |
| Architect and normal implementation chat | Astra 6.3 High | Astra 6.3 High | Fast |
| Native worker | Sol 6.1 Low | Astra 6.3 Medium | Fast |
| Codebase investigator | Sol 6.1 Low | Sol 6.2 Medium | Fast |
| General reviewer | Astra 6 Medium | Astra 6.3 High | Fast |
| Import topology reviewer | Astra 6 Medium | Astra 6.3 Medium | Fast |
| Writer | Sol 6.1 Medium | Sol 6.2 Medium | Fast |

The local configuration now uses Astra 6.3 Medium as the shared subagent default.
This also moves native `default`, `explorer` and any other unpinned subagent
to Astra 6.3 Medium unless overridden. Keep the built-in worker: defining a
custom agent with that name would replace its native instructions. Pin both
Sol roles explicitly. Do not change project-specific overrides, standalone
`/review`, the approvals reviewer, or the parent model and reasoning effort.

## Implementation sequence

1. **Check what is live before changing it.** Recheck the local model catalog,
   active Codex home, role links, and personal defaults. Verify ownership with
   the active home's `bin/codex-owner`. The role sources are live through links
   and direct `config_file` references. Prepare and validate the candidate in
   isolation before editing those sources. Preserve all existing work, notably
   the untracked writer and overlapping manifest, test, README and changelog edits.
2. **Prepare the four role files in `agents/`.** Set `model` and
   `model_reasoning_effort` explicitly per table, using `gpt-6.3-astra` and
   `gpt-6.2-sol`. Update stale inheritance comments. Preserve role instructions
   and permission declarations. No new worker, profile, hook or installer logic.
3. **Update checks and guidance.** Adjust the role assertions in
   `tests/test_codex_features_manifest.py` to check each model/effort pair.
   Keep installer coverage that arbitrary personal settings survive installation;
   old model strings in a preservation fixture need not be replaced. Update
   `README.md` (Subagent model routing) and `CHANGELOG.md` to describe the
   defaults, exceptions, speed inheritance and observed permission boundaries.
4. **Validate before activation.** Run the manifest and installer tests, then
   the repository suite and an independent diff review. Use only a temporary
   `--codex-home` for installer checks. Exercise fresh, separate-context
   spawns with `fork_turns="none"` and no explicit model or effort override.
   Check requested settings and observed turn metadata for every row, plus
   native `default` and `explorer`. Confirm worker edits in a disposable
   workspace and that investigators and reviewers only report findings.
5. **Activate separately when authorized.** Recheck the live diff and apply
   only the validated role changes. Back up the unmanaged personal
   `config.toml` privately, outside Git, and change only the existing
   `[agents]` keys `default_subagent_model = "gpt-6.3-astra"` and
   `default_subagent_reasoning_effort = "medium"`. Keep the existing parent
   `service_tier = "priority"` (Fast). Do not add a subagent tier default.
   Verify a fresh Architect chat and a normal supervised chat, including
   their subagents. Do not infer activation from existing conversations.

## What counts as an improvement

Compare the old and proposed routing on the same disposable snapshots and
briefs: a small fix, a change spanning modules, and a review with a known
regression. Keep Fast and the same acceptance checks in both runs. Check
retained behavior, missed defects, false positives and corrective rounds.
Measure elapsed time from assignment to verified result, including review
and corrections, not just generation speed. Repeat a surprising result
before attributing it to a model. Credits are informational, not the objective.

Reject silent model fallback, loss of Fast, broader permissions, or a quality
regression. If a repeatable slowdown appears, isolate the responsible role
before adopting that change. Restore only that role's previous settings or
the two prior personal defaults, preserving concurrent edits. Recheck fresh
spawns after rollback. No scheduled downgrade or automatic model switching.

## Separate requirement: enforce read-only review

**Requirement:** a reviewer must not acquire the developer's write access.
Apply this to both review roles. Extend the same protection to the investigator
as a recommendation, not a change to worker permissions. Treat model routing
and isolation as separate results: upgrading the model does not fix isolation.

The [subagent guide](https://learn.chatgpt.com/docs/agent-configuration/subagents)
describes inherited root speed and parent permissions. On desktop CLI
0.179.0-alpha.5.1, the first recorded turns for 68 general and 35 import
reviewers sampled on December 21 used workspace-write and on-request despite
read-only and never in the role files. Investigator turns showed the same
pattern. This describes permissions, not evidence that a reviewer wrote files.

### 1B experiment (2026-12-21, local time)

The Desktop engine above (commit `57b32ed8`) filters role overrides in
`codex-rs/core/src/agent/role.rs`. In `agent/child_config.rs`,
`apply_spawn_agent_runtime_overrides` reapplies the parent's live permission
profile and approval policy. Native spawn has no independent sandbox selector.
The lower-level app-server accepts permissions on `thread/start`, but the
Desktop chat creation tool does not expose them.

We tested a separate root with the **Desktop binary** (the CLI on PATH was
0.165.0), in a disposable Git repository. The successful runs used
`exec -s read-only -c 'approval_policy="never"' --ignore-user-config --ignore-rules`,
explicit paths to both review roles, subagents V2, Astra 6.3 High and
`service_tier="priority"`. We disabled apps, plugins, hooks, browser and
computer use, memories, permission requests and web search. With
`-a never exec` instead, all three turns recorded `on-request` despite a
denied write. Reject that result. Verify the effective policy on every turn.

- A native worker under the writable parent created the fixture and a marker.
  Both named reviewers under the separate root read the unstaged diff against
  the index and an untracked file. Both identified the fallback in
  `demo/loader.py` that masked an import error. We reproduced the change from
  `LIMIT = 10` on package import to `1000` via `runpy.run_path`.
- Root and child metadata showed read-only access, restricted networking,
  `never` and requested Fast. The reviewers kept Astra 6.3 High and Medium
  respectively. The sandbox denied the root's `touch`. Independently replaying
  the identical recorded permission profile with `codex sandbox` returned
  `EROFS` for both marker attempts. The reviewers themselves only read files.
- The root returned both findings through CLI JSON in 19.77 s including the
  write control. A repeat with tool inventory took 25.44 s. No external MCP
  or app connectors appeared in the reported tool lists. Native tools were
  still available. These are total times for one small fixture, not measured
  overhead relative to ordinary review.

## Speed limits

The local catalog listed Fast for both target models. Fast is a request, not
a latency guarantee. The [speed guide](https://learn.chatgpt.com/docs/agent-configuration/speed)
does not list Astra 6.3 for Ultrafast; the local catalog did not offer
Ultrafast for either target. Do not switch to older models to obtain it.
