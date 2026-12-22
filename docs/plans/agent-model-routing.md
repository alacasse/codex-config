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
has an opt-in [local prototype](#1b-local-prototype-2026-12-22). Ordinary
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

### 1B local prototype (2026-12-22)

**Status: experimental, explicitly invoked only.** The subsequent authorization
covers a repository-local launcher and tests. Ordinary Desktop review, global
instructions, installed roles, the installer and the 1A settings are unchanged.
Keep this out of the default workflow pending a deployment decision.

From the development session, run the following on a trusted, stationary Git
root. Add `--imports` for changes to local imports, entry points, path handling,
aliases or fallbacks. The caller chooses that scope.

```sh
python3 -I /home/alacasse/projects/codex-config/experiments/isolated_review.py --imports /absolute/repo
```

The caller needs permission to start the Desktop CLI with network access to
the model and create its own nested sandbox. On this host a normal sandboxed
shell failed the sandbox control. Request the host launch through the normal
approval mechanism. The review root itself must still run with read-only,
restricted network and never. If launching is unavailable, report a blocker.
Never substitute ordinary writable delegation.

- Read stdout as one JSON object. Exit 0 means `clean`, 1 means `findings`,
  2 means `blocked` (see `error`). Treat missing output or any unexpected exit
  as blocked. Inspect `reviews` by role for evidence and findings with path,
  line, severity and description. The coordinator's summary is not the verdict.
  Successful runs also return the root ID, validated settings, timings and basis.
  Duplicate keys, unexpected fields and noninteger numbers in child reports block
  the run. A finding from either role produces exit 1.
- The basis covers HEAD, binary staged and unstaged Git patches and the names,
  modes and contents of nonignored untracked regular files. The launcher
  compares the caller and isolated Git views (including global exclusions)
  before opening untracked files and compares fingerprints before and after.
  The live checkout check misses edits that revert, ignored files and nested
  worktrees.
  Use a small checkout without unrelated changes, custom filters, submodules or
  secrets. Inspect the evidence before relying on coverage of any particular file.
- The launcher pins the tested Linux Desktop binary version. A private temporary
  home holds role copies, the probe marker, the pinned test-quality-review
  instructions and temporary CLI state. It requires file-based ChatGPT auth.
  A mode-0600 file contains the current access and ID tokens and account
  metadata. The launcher leaves out the refresh secret and API keys. If the
  CLI needs a renewal, the review may fail. Do not retry with a copy of the
  complete [credential file](https://developers.openai.com/codex/auth/).
  The installed skill must resolve into a local Skills Git checkout containing
  the manifest revision. Only its SKILL.md blob is read from that revision.
  Git replacements and lazy fetching are disabled for that read. The home is
  removed on normal exit or handled failure. A hard kill can leave sensitive files under `/tmp/review-1b-*`.
  Use a trusted machine. Read-only allows host reads. This is not a confidentiality
  boundary. The launcher and local Git commands run outside the reviewer sandbox.
- User config, rules, plugins, apps, hooks, browser, computer use, image generation,
  memories, permission requests and web search are disabled or excluded.
  Root-level project Codex config and agent overrides and /etc/codex are
  unsupported. Local AGENTS.md remains available. An independent
  `codex sandbox` probe requires EROFS using the only accepted profile.
- After execution each thread must have one complete turn, the expected role
  instructions for children, separate V2 spawns, matching permissions, requested
  priority tier, model and effort, allowlisted trace events and tools, and a
  valid child report. Each child must successfully run the prescribed Git inspection
  and return nonempty output. A tool inventory alone cannot pass. This proves
  access to the change, not exhaustive reading. MCP events and unexpected tool
  calls in any thread, extra roles or a missing review block the result.
  These checks detect drift after the fact. They cannot undo side effects
  from a compromised CLI. Native sandboxed shell and patch tools remain available.
  Fast is a request. Local traces are private and disposable.

**Evidence on 0.179.0-alpha.5.1.** In a disposable Git checkout both named
reviewers quoted the local instruction token LOCAL-7Q4, described the staged
`cap(value: int) -> int` signature and located the unstaged fallback at
`demo/loader.py:3–4`. Package import capped 2000 at 10. Loading by path used
the untracked `limits.py` and returned 1000. The general-only run on a separate
comment change returned clean. Both general and import reviews used Astra 6.3
at High and Medium respectively. All three turns matched the restricted
read-only profile, never and priority. Replaying that profile denied opening
both the changed file and a worker marker for writing (EROFS). A development
worker wrote markers before and after review.

A temporary stdio MCP server recorded initialization and calls separately.
With its config loaded, never alone allowed initialization. Explicitly
preapproving the harmless mark tool in that temporary config produced both
markers. In the isolated trial the same configuration was injected into the
temporary home before exec. Neither marker appeared, all three inventories
excluded the tool and the agents reported no match. An early run blocked on
unexpected native goal tools. The launcher now disables them. Offline tests
cover missing roles, permission and routing drift, malformed reports, unexpected
tools and a changing diff. Run `pytest -q tests/test_isolated_review.py` without
model calls.

The first comparison took 30.47 s through the launcher (30.38 s inside exec)
versus 30.74 s for direct execution under the same read-only parent configuration.
After requiring the Git inspection call, the corresponding times were 43.65 s
(43.55 s inside exec) and 33.19 s. Local work outside exec took 0.09–0.10 s.
A repeat blocked on an unexpected tool call. A subsequent trial with the
pinned skill and event checks took 35.19 s (35.09 s inside exec). Model time
varied, and failed runs and retries matter. These trials cannot estimate the
cost relative to an already running Desktop parent.

The final witness trial without the refresh secret returned both findings in
34.91 s (34.80 s inside exec). Independent reviews used a disposable checkout
matching the full working diff, including pre-existing changes. The last 1B
follow-up found no remaining runtime blocker. Its test-isolation finding was
addressed by simulating both the presence and absence of system configuration
and checking the specific reason for malformed-report failures.

**Before deployment:** repeat on representative projects, decide how to
handle local Codex config and temporary auth, and revalidate the permission,
tool and trace contracts on any Desktop upgrade. No automatic invocation or
configuration changes are authorized by this experiment.

## Speed limits

The local catalog listed Fast for both target models. Fast is a request, not
a latency guarantee. The [speed guide](https://learn.chatgpt.com/docs/agent-configuration/speed)
does not list Astra 6.3 for Ultrafast; the local catalog did not offer
Ultrafast for either target. Do not switch to older models to obtain it.
