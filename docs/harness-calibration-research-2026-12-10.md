# Harness calibration research — 2026-12-10

Status: **Research candidate — not an accepted configuration change.**

## Question

Does the current Codex configuration improve task outcomes for the actual
principal and subagent models, or does some of its structure create unnecessary
work or reduce judgment? Find the smallest useful instruction set without
regressing user intent, architectural judgment, independent review, or safety.
This repository configures native Codex; no new execution runtime is proposed.

## Sources and evidence

- [Anthropic, Unhobbling agent harnesses, 2026-12-08](https://claude.dev/blog/unhobbling-agent-harnesses/).
- [Video and transcript supplied by André](https://www.youtube.com/watch/dr85dWcd5z4).
- [Anthropic, Fable 5.2 and Mythos 5.2](https://www.anthropic.com/claude-fable-and-mythos-5-2).
- [Freehand: The Bitter Lesson Comes to Agent Harnesses, 2026-12-01](https://arxiv.org/abs/2612.02442) and [project results](https://microsoft.github.io/FreeHand/).

Anthropic reports that mandatory specialist delegation, repetitive checks, and
per-tool-call reviewers increased expense on a small internal support benchmark
without better accuracy. Its later Fermat formalization used general-purpose
coordination tools, a stronger model, and parts of the earlier proof, so this is
not a controlled comparison of scaffolding alone. The authors recommend
before/after evaluations. Their Claude-specific audits are reference material,
not Codex commands. Freehand provides separate research including GPT-6-astra;
its stronger and smaller models respond differently to harness simplification.
Neither source establishes the best configuration for André's workloads.

## Current repository observations

Snapshot: default branch inspected on 2026-12-10; re-read current files before
acting.

- `global/AGENTS.md`: proactive delegation is an explicit user preference,
  conditional on a material benefit, rather than unconditional delegation.
  Independent review is required for non-trivial code/behavioral configuration
  changes; small low-risk changes are exempt. A topology review is additionally
  routed for relevant import changes. No per-tool-call review is prescribed.
  Scope/continuity, documentation and ownership rules encode concrete user
  expectations and authorization boundaries.
- `agents/*.toml`: three read-only specialist roles; investigation and review
  have separate scopes. The general reviewer already gates deeper test-quality
  analysis on concrete evidence rather than every changed test.
- `README.md`: ordinary subagents use user-configured Sol 6.1/low defaults;
  review roles select Astra/medium/Fast. Separate context is intentional to
  preserve role/model routing. Do not remove it on the assumption that a
  stronger principal implies stronger subagents. Check actual runtime selections.
- `codex-features.json`: only three skills in the default distributed set,
  pinned in `alacasse/skills`; this is not proof that no other skills, plugins,
  or MCP tools are installed locally. The installer does not own personal
  `config.toml`. Optional notifications are disabled by default.
- Existing issues [#27](https://github.com/alacasse/codex-config/issues/27)
  and [#15](https://github.com/alacasse/codex-config/issues/15) already cover
  related skill-pruning ideas. Their paths/assumptions may be historical; do not
  execute them literally or create a duplicate skill solely for this research.

## Research candidates

| Candidate | Hypothesis / discriminating experiment | Preserve |
| --- | --- | --- |
| Outcome-oriented prompts | Compare current instructions against a shorter version stating objective, rationale, constraints and observable completion criteria. Identify specific prose that changes decisions, not just word count. | Scope, approval and behavioral continuity; user-facing communication preferences. |
| Architecture posture | Replay ambiguous prioritization/design tasks where the agent prematurely implemented a narrow prototype. Compare baseline with concise intent/scope guidance and an explicit analysis-only task boundary. | Ability to challenge a premise, reason at the appropriate abstraction level, and distinguish discussion from authorization. |
| Delegation | Compare the existing proactive policy, discretionary delegation with a clear value criterion, and principal-only runs on low-risk tasks. Track redundant exploration and context savings. | Standing user preference, effective independent work, actual model routing and write isolation. |
| Independent review | Compare current final-diff review and selective extra specialist review on representative diffs with seeded defects. Measure unique actionable findings, missed regressions and false positives. Consider principal-only as a controlled low-risk comparator, not a production policy. | Independent review for material changes until evidence and user approval justify a change; deterministic checks and security boundaries. |
| Instruction and skill audit | Read actual instructions, role descriptions and pinned/locally installed skills. Classify stale rules, duplicates, contradictory directives, over-specific procedures, and generic reminders; trace each to a failure or contract. | Useful domain knowledge, role permissions, ownership, project-local adapters. Skill source edits belong upstream. |
| Tool selection | Inspect actual tool inventory and usage; compare general reads/search/shell with specialized tools on suitable tasks. Remove overlap only if no capability or security loss is demonstrated. | Sandbox, authorization, least privilege, portability and tool-specific invariants. |
| Reasoning and resource signals | Test real supported effort settings and visible time/token information when available. Measure premature completion and quality at comparable budgets. | Real enforced caps and quotas; never invent access to a remaining-usage counter or pretend a prompt is a hard limit. |
| Re-evaluation over model upgrades | Re-run a small representative suite after a material principal or subagent model change; revisit compensating instructions based on observed effects. | Stable user requirements and hard constraints regardless of model. |

## Evaluation approach (proposal)

Start with a read-only audit of effective global/repository instructions, role
layers, skill entrypoints and tool inventory. Report candidate file/line,
observed failure or purpose, proposed minimal diff, risk and a test that would
discriminate between keeping and removing it. Review Anthropic's prompt-audit
and harness-audit instructions as references; do not install or execute them
automatically. Prefer an existing review capability over building a new skill.

Use a few real, sanitized tasks spanning small edits, ambiguous architecture
discussion, multi-file implementation, investigation, and regression review.
Include at least one case where the desired result is a recommendation rather
than code and one where preserving an existing capability is essential. Define
acceptance criteria and known defects before running. Capture baseline using
the current checkout and verified effective settings. Test a single change at
a time before testing combinations. Repeat non-deterministic comparisons with
fresh sessions, equivalent repository snapshots, identical task briefs and the
same model, effort, tier, and tools unless that variable is under test.

Use isolated Codex homes and worktrees; never install candidates into the
active home. Verify isolation does not change tool availability or effective
role routing unexpectedly. Where available, record model/tier, elapsed time,
token usage, subagent count, duplicate reads, tool failures and human
corrections. If usage is not observable, record it as unavailable; do not
estimate subscription costs from API prices.

Primary outcomes are correct intent/scope, acceptance-test results, retained
behavior, detected defects and useful architectural judgment. Efficiency is a
secondary outcome conditional on those results. A decrease in tokens or
review calls alone is not success. Record negative and inconclusive results.
Use existing native tooling and a small manual evaluation table first; no new
automation framework, runtime, or mandatory review ritual is in scope.

## Decision boundary

No active instruction, agent, manifest, skill pin, model setting, or hook is
changed by this note. No evidence yet demonstrates that any current safeguard
is redundant. The next useful action is to inspect the effective configuration
and identify a small, reversible A/B candidate; obtain user approval before
changing standing delegation/review preferences or deploying a new default.
