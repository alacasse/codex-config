# Changelog

## 2026-12-29 - Carry the original case through Architect handoffs

A handoff could leave essential choices unresolved or lose the example that
showed why a change mattered. Pin Skills `74de249` for architecture-profile
1.12.0. Architect now resolves those choices before delegating and checks
the integrated result against the original need. Agent-role-tools 1.7.1
recognizes the previous Architect snapshot during standalone repairs.
The other role prompts, launchers and standalone skills pin are unchanged.

## 2026-12-29 - Select reasoning effort per Desktop chat

Empty role chats always inherited the default effort. Pin Skills
`fdb582f` for agent-role-tools 1.7.0, architecture-profile 1.11.0,
teacher-profile, researcher-profile and challenger-profile 1.3.0,
and experimenter-profile 1.2.0. Architect now passes the requested
effort to ordinary assignments and role launches. Each Desktop launcher
accepts an optional `--effort` and checks the server's response before
opening the chat. Personal settings and standard Run actions are unchanged.

## 2026-12-29 - Keep the native Desktop base for all five built-in roles

Four specialist launchers still replaced the model base. Pin Skills
`d0e0777` for agent-role-tools 1.6.0, architecture-profile 1.10.0,
teacher-profile, researcher-profile and challenger-profile 1.2.0, and
experimenter-profile 1.1.0. New Desktop chats receive the revised built-in
roles as retained developer messages, including renamed variants. Shortcuts
record their source for repairs. CLI profiles and custom prompts keep base
delivery. The standalone skills pin and project actions are unchanged.

## 2026-12-29 - Scope Architect coordination and protect launcher repairs

Architect could miss the limits of a continuing mandate or leave a review
unassigned. Pin Skills `f5acba2` for architecture-profile 1.9.0 and
agent-role-tools 1.5.0. Architect checks the user's current authorization
for each cross-chat action and verifies final review coverage and delivery.
Standalone setup rejects incompatible Architect prompt and launcher pairs
before writing. The four other role prompts, Desktop and CLI launch behavior
and standalone skills pin are unchanged.

## 2026-12-29 - Assign review and delivery responsibilities

Shared work could be reported complete with a missing review or unpublished
changes. Global instructions 3.13.0 assign reviews to each implementation
lead unless the coordinator explicitly takes one over. The coordinator checks
interactions and final review coverage. One lead per checkout handles
authorized delivery, verifies remote commits and reports anything left local
up front. Distribution and activation have separate checks when relevant.

## 2026-12-28 - Keep the native model base in new Architect Desktop chats

A replacement base carried the parent's Architect instructions into local
subagents. Pin Skills `1414cd1` for agent-role-tools 1.4.0 and
architecture-profile 1.8.0. The Linux Desktop launcher now retains the revised
Architect role in the parent as a developer message. It stops on a conflicting
base file or rejected injection. The CLI profile still uses the role as its
base. Other roles keep their prompts and delivery, with the common launcher
rebuilt from the same release. The standalone skills pin stays unchanged.

## 2026-12-22 - Request one-time access before restricted Desktop launches

Linux Desktop needs writable Codex home state even for launcher verification.
When the sandbox makes that home read-only, the first attempt could fail
during initialization. Agent-role-tools 1.3.1 pins Skills `bc6c6d8`. Its
launch and setup guides now direct Codex to verify the command and request
one-time approval on the first call, including `--check`, when allowed.
The five role profiles and their permissions are unchanged.

## 2026-12-22 - Update the three standalone Skills

Fresh installations lacked the latest review guidance. Pin Skills
`0326a26` for deletion evidence, explicit port-by-contract invocation and
redundant-test checks. The five role profiles keep their independent release.

## 2026-12-22 - Launch Architect from the selected Codex home

The project action hint could launch another installation when the shell
used a different Codex home. Print the selected launcher path and set
`CODEX_HOME` for that command, quoting both paths for the shell.

## 2026-12-22 - Add Experimenter and verify delegation instructions for five roles

The previous roles could investigate evidence and challenge a design but
lacked a dedicated role for controlled comparisons. Skills `f7c8d31` adds
opt-in experimenter-profile 1.0.0 and shared limits on delegation. Running
a trial requires explicit authorization in the Experimenter chat. The
installer checks each role's exact composition before switching links.
Upgrade agent-role-tools to 1.3.0, architecture-profile to 1.7.0 and
teacher-profile, researcher-profile and challenger-profile to 1.1.0.
The default role selection and bulk Architect action stay unchanged.

## 2026-12-22 - Install Challenger locally and update Architect supervision

The previous release could delegate research but lacked a role for checking
design guarantees. Add opt-in challenger-profile 1.0.0 and distribute Skills
`7f2f28e` through agent-role-tools 1.2.0. With a user mandate, architecture-profile
1.6.0 can select specialists, follow their work and verify counterexamples on
revision. Existing Teacher and Researcher prompts, permissions, shared project
actions and the independent skill distribution pin stay unchanged.

## 2026-12-22 - Distribute Researcher on request

Architect can now request a dedicated investigation, but the prior Skills
release had no Researcher role. Add opt-in researcher-profile 1.0.0 alongside
architecture-profile 1.5.0 and teacher-profile 1.0.1. They use the same
verified release of agent-role-tools 1.1.0. Projects can keep all three
actions locally. The shared Architect environment and standalone skills pin
are unchanged.

## 2026-12-22 - Avoid repeat approval for project instructions

Informal filenames could trigger a second approval request. Global instructions
3.12.0 now accept a clear request identifying the file and allow project
instructions as part of requested private repository setup. Public repositories
and those with unknown visibility still require explicit file-specific approval.

## 2026-12-22 - Prototype isolated review locally

Desktop reviewers can inherit developer write access. Add an opt-in
[1B launcher](docs/plans/agent-model-routing.md#1b-local-prototype-2026-12-22)
that starts a separate read-only root, validates the two review roles as
requested and returns JSON or an explicit blocker. No installation or
change to the normal review workflow.

## 2026-12-22 - Update subagent model routing

The investigator inherited the worker defaults, so raising worker effort
and changing its model would also move investigation off Sol. Pin investigation
and writing to Sol 6.2 Medium. Use Astra 6.3 High for general review and
Astra 6.3 Medium for import review. The personal defaults for native workers
and other unpinned agents move to Astra 6.3 Medium outside the installer.
Architect and normal chats keep Astra 6.3 High. All roles still request Fast
explicitly or through the parent. Permission declarations are unchanged.
Observed review and investigation turns could inherit parent write access.

## 2026-12-22 - Install a single reviewed release for roles

Architect and personal Teacher shortcuts had different rules for first
messages. Architecture-profile 1.4.0 and opt-in teacher-profile 1.0.0 now
require agent-role-tools 1.0.0. One verified Skills revision supplies both
profiles, launchers, shortcuts, setup and launch instructions. Explicit
tasks use the shared procedure. Empty launches still open empty chats.
Partial upgrades reject incompatible installed consumers. The installer
attempts to undo interrupted link switches before state publication.
Project actions and the independent standalone skill pin are unchanged.

## 2026-12-21 - Remove the local Architect implementation

Desktop project discovery still imported the old launcher. It now uses a
dedicated client for `project/list`, so status and pruning remain available
without an installed role. The profile, prompt and launcher now live only in
Skills. Recorded links can be upgraded after their old sources disappear.

## 2026-12-21 - Distribute Architect from Skills

Separate copies of Architect could diverge between CLI, Desktop and the launch
skill. The architecture-profile feature now links all four generated artifacts
from one verified Skills bundle. It can fetch an unpublished pin from local Git
with `--architect-repo` and reuses the verified bundle offline. The three
standalone skills retain their existing pin.

Architect could implement changes itself or leave coordination to the user.
For requested work outside architecture, the profile now defaults to separate
normal Codex chats, subject to tool permissions. Architect follows key decisions
and corrections through verification during the active turn. Design approval
alone leaves the conversation in design mode.

## 2026-12-21 - Focus tool output on relevant evidence

Bulk output and repeated reads can crowd out useful evidence. Global
instructions 3.11.0 ask agents to start with targeted reads, reuse current
findings and expand the search when needed. This should reduce repetition
while preserving diagnostics, exit status, verification and required reviews.

## 2026-12-21 - Align the Architect skill catalog format at creation

Desktop resume could republish the skill catalog after an Architect chat was
created with the older format. Set `features.skill_catalog_deltas=true` only
for the launcher's `thread/start` RPC, unless the effective configuration
explicitly disables it. Keep the strict profile and ordinary chats unchanged.

## 2026-12-18 - Explain missing Architect commands after installation

A valid project link could leave an open chat without a Run command. Project
action installation and status now explain how to refresh the chat and launch
Architect directly. They flag folders outside Git where Desktop may omit the
command.

## 2026-12-12 - Make engineering tradeoffs explicit in Architect

The Architect prompt left guidance on code quality, security and resilience
implicit. Ask Architect to flag relevant design weaknesses, explain their
consequences and weigh established practices against project constraints.
This helps users judge when a change is worth its cost during design discussions.

## 2026-12-12 - Distribute the Architect action across local Desktop projects

The home launcher alone did not register a command in each project. Add an
explicit `--project-actions` installer mode that discovers Desktop roots, links
a shared environment and records local Git exclusions. Preserve existing project
environments and keep project status and pruning separate from home operations.

## 2026-12-12 - Open an Architect chat in Linux Desktop

Desktop has no per-chat configuration profile picker in the tested build.
The architecture-profile feature now installs `bin/codex-architect`. Its
project action opens a fresh chat using the installed prompt, preserves the
initial context on handoff and leaves ordinary chats unchanged. The terminal
prints a recovery link because empty chats can disappear from the sidebar.

## 2026-12-12 - Add an architecture collaboration profile

Codex's implementation-oriented behavior can prematurely turn brainstorming
and system design into code changes. Add an independently selectable native
configuration profile that replaces the model's base instructions and permits
requested workspace design artifacts, including documentation, contracts,
skeletons, and scoped prototypes. Keep normal Codex behavior and personal
configuration unchanged; production implementation requires explicit intent.
Use the existing installer and ownership tooling rather than a new runtime.
Desktop profile selection was unverified when the CLI profile was added.

## 2026-12-08 - Add a professional writing agent

The custom agent bundle now includes `writer` for drafting and editing in the
requested language while preserving the author’s voice and factual claims.

## 2026-11-30 - Install selected upstream skills with codex-config

Moving skill development to `alacasse/skills` left fresh installations
without the three skills previously distributed here. The manifest now pins
the upstream commit and selects the skills the installer links into Codex.
The default install includes all three. Installing `custom-agents` also
installs `test-quality-review` for the reviewer. The CV skill remains available
separately. Ownership inspection directs content edits to the upstream repository.

## 2026-11-30 - Move reusable skills to alacasse/skills

### Problem

Reusable skills were coupled to the personal Codex configuration installer.

### Decision

- Transfer `port-by-contract`, `test-quality-review`, and `dead-surface-audit`
  to `alacasse/skills` and remove their manifest features and local content tests.
- Document separate installation and migration using the existing safe pruning
  behavior. Preserve all custom agents, including the reviewer's conditional
  use of `test-quality-review`, and document its installation prerequisite.

### Expected effect

Skills can evolve independently while this repository continues to own global
instructions, agents, hooks, and installation tooling. Existing managed skill
links require an explicit migration; a normal install does not remove them.

## 2026-11-12 - Keep workstream documentation continuous

### Problem

After a rollback or change of direction, agents could resume an obsolete plan or
duplicate current status across documents. A later session then had to reconstruct
which decisions, validations, and next actions were still applicable.

### Decision

- Resolve project documentation for ongoing workstreams, not just status questions.
- Resume from the designated current source and verify relevant repository state.
- Keep changeable status in one authoritative location and link rather than
  restating it across documents.
- Update the existing status when a change of direction or material progress
  changes the point of resumption, preserving dated evidence and superseded plans.
- Avoid new tracking files, unnecessary documentation edits, and unsupported
  assumptions about user decisions.
- Publish `global-instructions` 3.9.0.

### Expected effect

Agents should be able to resume multi-session work from a current, verifiable
starting point without propagating stale plans or parallel versions of status.
This is project-neutral guidance, not an automated consistency guarantee.

## 2026-11-11 - Make review conclusions actionable

### Problem

A review could accept a fix while describing another defect without stating
its severity, relationship to the change, or whether it blocked acceptance.
The user had to ask for the conclusion and next action.

### Decision

- Require verdict-first evaluations that explain material risks and recommended
  actions without burying the decision in implementation details.
- Make the principal agent synthesize delegated findings into one conclusion.
- Require the general reviewer to distinguish in-scope blockers, independent
  follow-ups, and uncertainty, without imposing a rigid report template.
- Publish `global-instructions` 3.8.0 and `custom-agents` 2.2.0.

### Expected effect

Review reports should make acceptance and remaining work understandable at
first reading, without suppressing defects or replacing supporting evidence.
These instructions guide behavior; they do not guarantee compliance.

## 2026-11-02 - Tie retirement authorization to the capability

### Problem

Permission to remove an implementation could still be mistaken for permission
to retire its observable capabilities.

### Decision

- Require retirement authorization to cover the specific capability being dropped.
- Explicitly retain autonomy for obsolete-code deletion that preserves capabilities.
- Bump `global-instructions` to 3.7.1.

### Expected effect

Clarify the authorization boundary without adding approval requests for
behavior-preserving cleanup or capability retirement already authorized.

## 2026-11-02 - Clarify intent before functional retirement

### Problem

A temporary focus on one case could be interpreted as permission to discard
other working capabilities. Repeating that interpretation in project documents
could then make an unintended reduction appear to be an accepted decision.

### Decision

- Distinguish work prioritization, implementation replacement, and functional retirement.
- Inspect concrete behavioral impact and replacement coverage before reducing functionality.
- Ask a focused question before an ambiguous instruction causes unapproved
  capability loss, including before recording that loss as an accepted decision.
- Preserve autonomy for behavior-preserving refactors, redundant-test removal
  with retained protection, and explicitly authorized functional retirement.
- Keep agent interpretations distinct from user decisions in plans and handoffs.
- Bump `global-instructions` to 3.7.0; add no phrase-presence tests.

### Expected effect

Codex should surface conflicts between a literal reading and the user's objective
before removing capabilities, without requiring approval for routine refactoring.
The instruction states the desired behavior; it is not a guarantee of compliance.

## 2026-10-23 - Remove low-value wording and version tests

### Problem

Tests froze phrases and line breaks in agent instructions and skills without
demonstrating the behaviors their names claimed. A harmless wording change
already broke one test. Hardcoded release versions also required repeated
test edits, and a JSON round-trip assertion only exercised the standard library.

### Decision

- Remove prose and vocabulary presence checks, including three dedicated test
  files; retain structured agent configuration and installation checks.
- Remove release-number snapshots and compare installed or reported versions
  with the manifest instead. Keep explicit versions in upgrade fixtures.
- Remove the redundant JSON round-trip test; retain manifest validation.
- Add no replacement agent evaluation framework or wording assertions.

### Expected effect

Instruction edits and version bumps no longer require unrelated test updates.
Tests continue to protect configuration, ownership, and installation behavior
without implying that phrase presence proves agent compliance.

## 2026-10-23 - Concrete human-facing communication

### Problem

Global instructions defined how Codex should work but left communication
preferences implicit. Abstract process labels could obscure actual proposed
changes or make an unidentified next step sound like a complete plan.

### Decision

- Add human-facing communication guidance to the global instructions.
- Use natural Quebec French with established English engineering terminology
  when speaking to the user; leave documentation language to each repository's
  instructions and conventions.
- Lead with concrete answers, actions, and expected results, distinguish facts
  from recommendations and uncertainty, and explain the scope of requested
  approvals without imposing a fixed response format.
- Bump `global-instructions` to 3.6.0 and align existing version assertions.

### Expected effect

Development conversations should be clearer and easier to act on, with detail
proportionate to the decision and no global documentation-language requirement.

## 2026-10-11 - Conditional test-quality skill use in reviews

### Problem

The general reviewer could identify low-value tests but did not know when to
use the dedicated test-quality skill. Its broad description also made routine
test changes appear sufficient to activate an in-depth audit.

### Decision

- Let the existing reviewer screen tests during normal diff review and invoke
  `$test-quality-review` only when concrete quality or regression-confidence
  concerns warrant deeper analysis.
- Use `delta-only` for substantive changed-test risks and `focused` only for
  material concerns beyond the diff or explicit focused requests.
- Never trigger `full-audit` automatically; keep findings in the normal review,
  without another agent or unrelated test-suite work.
- Narrow skill discovery metadata to explicit audits and evidenced concerns.
- Publish `custom-agents` 2.1.2 and `test-quality-review` 1.1.2.

### Expected effect

The general reviewer can consult specialized guidance when it adds value
without systematically loading the skill for ordinary test changes.

## 2026-10-11 - Reviewer checks for redundant tests

### Problem

General diff review identified missing regression protection but did not
explicitly assess whether newly added tests provided useful additional
confidence. Redundant tests could increase suite cost and maintenance without
protecting distinct behavior.

### Decision

- Extend the existing read-only general reviewer to identify materially
  redundant tests, ineffective assertions, and tests that mirror implementation
  or mocked behavior.
- Keep the assessment restricted to changed tests and directly relevant
  existing coverage. Preserve intentional overlap for distinct failure modes.
- Report only actionable issues with concrete costs, and retain the existing
  proportional review policy without requiring another agent or skill.
- Publish `custom-agents` version 2.1.1.

### Expected effect

When general review is requested for changes containing tests, the reviewer can
surface unnecessary test burden without triggering a broad suite audit or
altering model routing, reviewer permissions, or delegation policy.

## 2026-10-10 - Proportionate delegation and independent review

### Problem

Standing delegation guidance encouraged using available agent capacity, while
every code or behavioral configuration change required a separate review. This
could add unnecessary coordination and reviewer work to short, low-risk tasks.

### Decision

- Keep proactive delegation when bounded, independent work materially improves
  speed, quality, or main-thread context usage.
- Prefer substantial exploration and independent checks; avoid delegation for
  short, sequential, or tightly coupled work.
- Require independent review for non-trivial code and behavioral configuration
  changes, with proportionate validation for small, low-risk changes.
- Scope additional import-topology review to material relevant changes.
- Preserve explicit role routing, separate contexts, and model/effort selections.
- Publish `global-instructions` version 3.5.0.

### Expected effect

Low-risk changes can finish without unnecessary subagents or reviews; complex
changes retain independent checks, and specialized agent behavior is unchanged.

## 2026-10-07 - Standing delegation and independent review

### Problem

Desktop sessions can require an explicit request before spawning subagents.
The personal instructions did not supply that request, so agents could carry
out implementation and validation alone despite the user's preference.

### Decision

- Explicitly request useful subagent delegation in global personal instructions.
- Use available capacity for bounded work with clear ownership and integration.
- Require a separate reviewer for code and behavioral configuration changes.
- Select configured investigation, worker, general review, and import-topology
  review roles explicitly rather than leaving their use to generic delegation.
- Default to separate subagent contexts so full-history inheritance does not
  replace central defaults or specialist model and effort selections.
- Publish `global-instructions` version 3.4.0 through the existing source link.

### Expected effect

Agents reading the global instructions can delegate without a repeated user
prompt and must obtain independent review before declaring changes complete.
Existing sessions may need a fresh instruction load; the app's vendor-owned
mode and concurrency limits remain unchanged.

## 2026-10-02 - Native subagent model routing

### Problem

The investigator and import-topology reviewer pinned the same older model,
preventing ordinary subagents from following a central default and giving
review no distinct selection. Their read-only scope was only an instruction.

### Decision

- Use native user-level `[agents]` defaults for ordinary model/effort choices;
  remove the investigator's pins and document Sol 6.1 low activation without
  adopting or rewriting the user's personal config.
- Preserve import-topology review and add a general `reviewer`, both explicitly
  selecting Astra medium and Fast. Retain these two necessary role exceptions.
- Enforce read-only sandboxing without approval escalation for custom roles.
- Publish `custom-agents` version 2.1.0 through the existing symlink installer.
- Document native `config_file` bindings to canonical source files because the
  current desktop runtime refuses to apply role layers through symlinks.
- Keep principal settings, native worker permissions, `/review`, approval
  review, and disabled notifications unchanged. Ordinary Fast inherits the
  principal's existing `priority` tier; no unsupported subagent-tier key is used.

### Expected effect

Ordinary subagents share one native model/effort choice. Named reviewers use
the approved review selection and report findings without applying fixes.
Future model changes use the central defaults or the two documented review
exceptions, without a custom execution framework or automatic fallback.

## 2026-08-31 - Disable completion notifications

### Problem

The installed principal-agent `Stop` hook sent a notification whenever Codex
finished a turn, even though completion notifications were no longer wanted.

### Decision

- Remove the `Stop` registration from the active repository-owned hook file.
- Preserve the former registration as an explicit example for intentional
  restoration.
- Publish `agent-notifications` version 1.0.1.

### Expected effect

The active `~/.codex/hooks.json` symlink no longer triggers completion
notifications, while the notification implementation and restoration example
remain available.

## 2026-08-31 - Explicit port-by-contract invocation

### Problem

Automatic invocation repeatedly restarted contract extraction during rewrite,
migration, replacement, and behavior-preservation work even when an accepted
contract already existed as the durable authority.

### Decision

- Disable implicit invocation for `port-by-contract` while preserving explicit
  `$port-by-contract` use.
- Publish `port-by-contract` version 2.0.2.

### Expected effect

Agents consume accepted contracts during ordinary design and implementation
work, while users can still explicitly invoke the skill to produce or revalidate
an implementation-neutral contract.

## 2026-08-20 - Documentation and target repository roles

### Problem

When local project documentation lived in an independent repository, an agent
could confuse the repository that owned the documents with the repository where
the documented implementation and branch workflow applied. Moving that
workflow into global configuration would instead leak one project's topology
into every repository.

### Decision

- Require agents to identify a separate documentation repository and target
  repository before acting.
- Apply implementation, branch, pull-request, test, and release instructions
  only to the repository they name, without mirroring the target's branch
  structure into the documentation repository.
- Keep project-specific repository names and workflows in selected project
  documentation while global configuration remains project-neutral.
- Publish global instructions version 3.3.0.

### Expected effect

Independent documentation repositories retain their own simple workflow,
project-specific implementation policy stays with the project it describes,
and global Codex guidance prevents scope transfer without imposing one
project's branch model everywhere.

## 2026-08-20 - Fail-closed instruction-file ownership

### Problem

An agent could follow a local instruction overlay yet still write a local
workflow policy into a public repository instruction file. Reading the
instruction chain alone did not force the agent to identify the target's scope
and owner before editing it.

### Decision

- Before editing `AGENTS.md` or `CLAUDE.md`, require classification of the
  target as global configuration, public repository guidance, or a local
  overlay.
- Require commentary to name the exact target, owner, and governing instruction
  before writing, then route the change to that owner.
- Require explicit authorization naming a public repository instruction file
  before changing it.
- Publish global instructions version 3.2.0.

### Expected effect

Instruction-file edits fail closed at the ownership boundary, local workflow
policy stays with its established local owner, and public repository guidance
changes only when the user deliberately authorizes that exact surface.

## 2026-08-19 - Repository-local project documentation root

### Problem

Codex discovers project instructions only from the repository root down to the
current working directory. A session started at the root therefore cannot use a
documentation index nested under `docs`, while choosing between multiple
documentation directories by their mere presence creates ambiguous authority.

### Decision

- Resolve one documentation root for status, planning, decision, and
  architecture questions from the local Git setting `codex.docs-root`, with
  `docs` as the implicit default.
- Accept only existing repository-relative directories that resolve within the
  repository.
- Treat the selected `AGENTS.md` as a documentation index without replacing the
  normal Codex instruction chain.
- Publish global instructions version 3.1.0.

### Expected effect

Repositories keep a conventional `docs` default, local clones can select a
private documentation root without changing tracked files, and maintainer-owned
instructions remain distinct from the selected documentation context.

## 2026-08-13 - Repository-owned GitHub label setup

### Problem

The tracker adapters named triage and Wayfinder labels without a repository
command to verify or provision them, and the documented external-PR query used
a GitHub CLI field unsupported by the installed command.

### Decision

- Add an explicit, check-only-by-default label setup command with offline unit
  tests and an approval-gated `--apply` mode.
- Create only labels with approved metadata and never overwrite an existing
  same-name label.
- Discover external pull requests through paginated REST data and inspect each
  selected pull request with `gh pr view --comments`.

### Expected effect

Repository-local tracker adapters can be verified reproducibly before use,
label creation remains idempotent and reviewable, and external pull-request
triage uses fields provided by GitHub's REST response.

## 2026-08-13 - Current instruction and skill authority

### Problem

An orphaned nested instruction file and transition-era wording still described
deleted configuration responsibilities. Three surviving skills also carried
scope language about execution machinery unrelated to their current behavior.

### Decision

- Keep durable global preferences in `global/AGENTS.md` and current repository
  development contracts in the root `AGENTS.md`; remove `.codex/AGENTS.md`.
- Describe repository ownership positively and keep optional indexes
  non-authoritative without an activation policy.
- Describe the focused skills directly and publish patch versions for global
  instructions, dead-surface audit, test-quality review, and port by contract.

### Expected effect

Only applicable instruction surfaces remain active, repository scope is clear,
and installed metadata advertises the cleaned skill behavior without reviving
legacy vocabulary through tests.

## 2026-08-13 - Conflict-safe installation preflight

### Problem

Installation classified and changed targets one at a time, so a conflict on a
later target could leave an earlier managed symlink partially retargeted.
Lexically relative manifest sources could also escape the repository through a
symlink.

### Decision

- Preflight every selected target before applying any symlink or backup change.
- Reject manifest sources whose resolved paths are outside the repository.
- Preserve managed retargeting, foreign-conflict protection, forced backups,
  dry runs, pruning, and installed-state convergence.

### Expected effect

Known target conflicts fail without partial installation, installed metadata
still converges on version-only upgrades, and every installed source remains
owned by this repository.

## 2026-08-13 - Global and repository instruction separation

### Problem

The repository root `AGENTS.md` was both the source installed into every Codex
home and the development guide for `codex-config`. Repository paths, issue
policy, and validation rules therefore leaked into unrelated projects, while
work in this repository could load the same content twice.

### Decision

- Install global operating preferences from `global/AGENTS.md` and keep the
  root `AGENTS.md` repository-local.
- Install the ownership helper as `bin/codex-owner` so the global guard does not
  depend on a checkout-specific path.
- Safely retarget a changed feature source when the existing symlink exactly
  matches the source recorded by the previous installed state.
- Publish global instructions version 3.0.0.

### Expected effect

Codex receives project-neutral defaults globally and `codex-config` guidance
only while working in this repository. Existing managed installations upgrade
without weakening conflict protection or requiring `--force`.

## 2026-07-25 - Codex commit attribution

### Problem

Codex-assisted commits were not consistently attributed across repositories.

### Decision

Require commits to include the standard Codex co-author trailer exactly once
when Codex materially contributes, and publish global instructions version
2.0.1.

### Expected effect

Future Codex-assisted commits use consistent GitHub-compatible attribution
without marking human-only commits.

## 2026-07-21 - Native-first restoration candidate

### Problem

The repository had grown into a second planner and agent-execution runtime,
while its independently useful configuration installer and focused guidance
were difficult to separate from that machinery.

### Decision

- Preserve the complete experimental lineages in the following archival
  branches: `archive/batch-runway-master-20260721`,
  `archive/command-owner-redesign-20260721`,
  `archive/batch-runway-rogue-master-20260721`, and the two
  `archive/batch-runway-stash-20260721-*` branches.
- Remove the custom planning, queue, runner, and mandatory worker/reviewer
  system from the restoration candidate.
- Retain the generic installer, ownership inspection, independent skills,
  focused read-only agents, and opt-in notification hook.
- Add generic stale managed-link reporting and safe pruning to support upgrades
  from older installed manifests.

### Expected effect

`codex-config` again has one coherent purpose: install and document personal
Codex configuration without duplicating native Codex orchestration.
