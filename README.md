# Codex Config

Source-controlled Codex configuration delivered by a manifest-driven installer.
The repository configures Codex; it does not implement a task-execution runtime.

## What this repository owns

- a generic feature installer with isolated-home, dry-run, status, and stale
  managed-link cleanup support;
- distinct global operating instructions and repository-local development
  guidance;
- a project-neutral documentation-root selector with a repository-local
  override;
- ownership inspection for repository-managed Codex paths;
- read-only investigation and review agents, plus a professional writing and editing agent;
- an independently selectable architecture collaboration profile;
- distribution of selected skills from a pinned upstream Git revision;
- completion-notification resources with the active `Stop` hook disabled;
- compact repository-specific issue and triage configuration.

## Install

Preview the default installation without writing:

```bash
./install.sh --dry-run
```

Install the default feature set:

```bash
./install.sh
```

Use an isolated Codex home for tests or evaluation:

```bash
./install.sh --codex-home /tmp/codex-home
```

List or select features:

```bash
./install.sh --list
./install.sh --feature custom-agents
./install.sh --all
```

The manifest at `codex-features.json` is the source of truth for feature names,
versions, dependencies, skill selection, and installation targets. Default-enabled
features install unless `--feature` or `--all` selects another set.

Targets are symlinks. Existing real files and foreign symlinks are preserved;
`--force` is required to back up a real-file conflict or replace a conflicting
symlink during installation. When a feature changes the source for an existing
target, the installer retargets it without `--force` only if the current symlink
still matches the source recorded in installed state.

The repository root `AGENTS.md` contains development instructions for this
repository. The separate `global/AGENTS.md` is installed as the Codex-home
`AGENTS.md`, so repository paths and policies do not leak into other projects.

## Architect, Teacher, Researcher, Challenger and Experimenter profiles

The default install also makes the optional `architect` configuration profile
available. Installing it does not activate it or change the ordinary Codex
configuration. All five built-in roles keep the native model base and
independent developer instructions in new Linux Desktop chats. The launcher
delivers the role as a retained developer message. CLI profiles still use
the role as the model's base. Existing chats keep their original instructions.

The bundled profiles use a workspace-write sandbox. Architect uses it for
explicitly requested design artifacts. The model, reasoning effort, service
tier, approval policy and other defaults come from personal configuration
unless a higher-precedence setting overrides them.

On Linux Desktop, ask Architect to set reasoning effort for a specific
new chat. For example, “Open an empty Researcher chat at xhigh” or
“Start a high-effort implementation chat to fix the failing parser test.”
Ordinary assignments use the native `thinking` option. Role launchers
accept `--effort=low|medium|high|xhigh|max|ultra` where supported by the
model. An explicit level applies to that chat alone and can be changed
later. Omitting it or using a standard Run action keeps the default.

```bash
./install.sh --feature architecture-profile --dry-run
./install.sh --feature architecture-profile
```

From the project you want to design, start a new CLI session:

```bash
codex --profile architect
```

Start a normal implementation session with `codex` (without the profile).
Architect is your primary design partner. Use ordinary collaboration mode for
open-ended design, research, code and diff review, examples and documentation.

Before handing off implementation, Architect resolves essential design
choices and describes what users or callers should observe. When a plausible
solution could miss the goal, the brief includes a case that exposes the
difference and its original reference where available. Architect follows
that case through the integrated result against the original request and
any approved scope changes.

Design approval alone starts no work. With your explicit authorization to
delegate implementation, Architect uses separate normal Codex chats by
default. This includes small code edits, skeleton and prototype
files, refactors and tests. When authorized to supervise, Architect follows
up on corrections during the active turn and verifies the integrated result.
Each implementation lead obtains the required reviews unless Architect
explicitly takes over a specific review. Architect checks coverage of the
final changes and their interactions and flags missing reviews.
You can explicitly request execution here or skip follow-up. If a tool needs
additional permission to create a chat or send a message, Architect asks for
it. If tools are unavailable, it provides a handoff or the last verified status.

### Install or upgrade roles

Teacher, Researcher, Challenger and Experimenter are opt-in. For a fresh
home, install Experimenter with `./install.sh --feature experimenter-profile`
and start it with `codex --profile experimenter`. Substitute `teacher`,
`researcher` or `challenger` in both commands for the other roles.

Experimenter designs a reproducible comparison. It starts with a protocol
and read-only inspection. Only the user's direct, explicit authorization
in the Experimenter chat can permit an isolated local trial, including
setup and cleanup. An Architect assignment alone cannot authorize a run.
The profile keeps the standard workspace sandbox.

In a new local Desktop chat, ask “Open Challenger” for an empty conversation
or “Ask `$challenger` to check the retry guarantee in design.md” to give it
a task. Personal shortcuts work across projects without a project action.
Challenger looks for a reachable counterexample, then rechecks it when the
proposal changes. Its read-only scope comes from the prompt. The profile
keeps the standard workspace sandbox.

Give Architect a direct, explicit mandate in the current conversation.
“Review our retry guarantee. Use the sessions you need, monitor results
and follow up on gaps” covers that assignment. To extend it, add “For the
rest of this conversation, do the same for later retry reviews.” Architect
can reuse that authority for covered tasks here. Before each action it checks
the current scope, any restrictions or revocation and the tool's permissions.

Opening alone creates an empty chat. Monitoring alone permits no messages.
A first task alone grants neither follow-up nor supervision. Relayed requests
cannot grant authority. Authorize the work separately, including any
implementation, tests, publication or installation.

Researcher investigates a question and synthesizes the evidence. Its prompt
asks it to work read-only by default. The profile allows workspace writes
for authorized research documents. Architect can use a separate Researcher
conversation for deeper investigation with your permission.

For upgrades, use the same persistent checkout. Select every installed role
and any role you want to add. For example, to add Experimenter to the other
four roles without installing unrelated features, use this sequence.

```bash
./install.sh --status
roles=architecture-profile,teacher-profile,researcher-profile,challenger-profile,experimenter-profile
./install.sh --feature "$roles" --dry-run
./install.sh --feature "$roles"
./install.sh --status
```

All five features require `agent-role-tools`, installed once before their
shortcuts. It links `skills/agent-role-setup` and `skills/agent-role-launch`.
Each role links `<role>.config.toml`, `prompts/<role>.md`, `bin/codex-<role>`
and `skills/<role>` under `$CODEX_HOME` (default `~/.codex`). A partial
upgrade stops if the omitted role would use a different release. Inspect
each reported consumer. A cold dry run plans links without fetching files.
The actual install verifies the complete bundle before switching links.

[Skills](https://github.com/alacasse/skills) owns the five roles, the generator
and the launch procedure. The existing `skill_distribution.architect` switch
selects the reviewed release. A clean Git fetch from GitHub (or the same
commit via `--architect-repo /path/to/skills`) supplies the five shortcuts
and both shared skills.
Keep `.skill-sources/architect-<commit>/` and previous bundles in place.
Use `python3 -EsB` when running the installed setup script to avoid bytecode
in the verified cache.

Each built-in Codex prompt contains the exact bytes of `assets/<role>.md`,
two LF bytes and `assets/delegation.md` from `agent-role-setup`. The installer
checks both hashes and composition. The shared rules let each primary role
use subagents within its mandate. They report only to their lead and may
neither delegate further nor access other chats. Only Architect can
coordinate conversations under an explicit user mandate.

In standalone setup, a renamed `--builtin` keeps the original role's shared
instructions and Desktop delivery. A custom `--prompt FILE` supplies the
entire base even under a built-in name. Each `--extra-prompt` appends a
snapshot in argument order. New shortcuts record the original `--builtin`
selector or `--prompt FILE` without storing a custom file path.

For repairs, reuse the original source and ordered extras. Setup preserves
recognized older prompt and launcher pairs and leaves old shortcuts unmarked.
It can recreate a missing launcher for a recognized retained-message prompt.
An older built-in prompt that replaced the base needs its original launcher.
If the pair is incompatible, setup stops before writing. If an unmarked
shortcut leaves the source uncertain, restore a trusted backup or choose a
distinct name and title. Use this repository's installer for managed links.

**Migrating personal files and rolling back**

1. Inspect every destination with `"$CODEX_HOME/bin/codex-owner"`. Check
   both user skill roots and project discovery for duplicates. Save link
   destinations, personal files, installer state (`codex-config/installed-features.json`),
   project actions and any affected environments outside skill discovery.
   Preserve symlinks with `cp -a`. Stop on unexpected changes.
2. For an explicitly approved Teacher migration only, compare the personal
   profile, prompt, launcher and `~/.agents/skills/teacher` to the saved
   snapshot. Move these four originals outside discovery before the dry run.
   The new shortcut delegates explicit tasks to `agent-role-launch`.
   Empty launches stay empty. Do not use force or global pruning.
3. Run the commands above. Check the resolved links, hashes, CLI profiles
   and skill discovery in a fresh client. Verify project menus separately.
4. Link updates are sequential. On an I/O error or Ctrl+C before state
   publication the installer attempts to restore prior links in reverse order.
   After a hard interruption or to roll back, compare each link to both
   inventories. Stop on foreign files. Remove only links to the new release,
   restoring old shortcuts before withdrawing shared skills. Restore the
   personal files and exact saved state. Verify destinations and `--status`
   again. A prior version may now be listed as upgradeable.

**Review a future release**

Review the published generator and dependencies first. This command executes
the specified commit in a temporary checkout and prints a unified diff.
It does not change the approved release.

```bash
python3 scripts/architect_bundle.py --revision "$sha" --approve-generator "$sha"
```

Review the diff, update `REVISION` in [architect_bundle.py](scripts/architect_bundle.py),
[the inventory](scripts/role_bundle_hashes.json), the release test and affected
feature versions together. Leave the independent standalone skills pin alone.
Rehearse installation, migration and rollback with temporary homes.

### Linux Desktop action

After installing `architecture-profile`, open a local project in Codex and add
an **Architect** action in the project's local environment settings. Use this
command in the integrated terminal or the action:

```sh
"${CODEX_HOME:-$HOME/.codex}/bin/codex-architect"
```

For a selected project, use the following actions in its local environment.
Add only missing entries for installed roles. Leave shared symlinks alone.
When a root belongs to multiple projects, select the intended project explicitly
and append its verified `--project-id` to the command.

```toml
[[actions]]
name = "Architect"
icon = "tool"
platform = "linux"
command = '"${CODEX_HOME:-$HOME/.codex}/bin/codex-architect"'

[[actions]]
name = "Teacher"
icon = "tool"
platform = "linux"
command = 'python3 -I "${CODEX_HOME:-$HOME/.codex}/bin/codex-teacher" --title=Teacher'

[[actions]]
name = "Researcher"
icon = "tool"
platform = "linux"
command = 'python3 -I "${CODEX_HOME:-$HOME/.codex}/bin/codex-researcher" --title=Researcher'

[[actions]]
name = "Challenger"
icon = "tool"
platform = "linux"
command = 'python3 -I "${CODEX_HOME:-$HOME/.codex}/bin/codex-challenger" --title=Challenger'

[[actions]]
name = "Experimenter"
icon = "tool"
platform = "linux"
command = 'python3 -I "${CODEX_HOME:-$HOME/.codex}/bin/codex-experimenter" --title=Experimenter'
```

Press **Ctrl+Shift+P** in a local conversation and choose **Run: Experimenter**,
**Run: Challenger**, **Run: Researcher**, **Run: Teacher** or **Run: Architect**.
Each opens a new empty conversation.
The current chat keeps its role. Installing the home features does not add
project actions. Bulk distribution remains Architect-only. In a project
using the shared symlink, you can open Researcher from the project root
without editing the shared environment.

```sh
python3 -I "${CODEX_HOME:-$HOME/.codex}/bin/codex-researcher" --title=Researcher
```

Keep existing actions and setup scripts. A new environment also needs a
top-level `name` and a `[setup]` section with `script = ""` before the actions.
Run from a registered Desktop project root.
The launcher matches the current directory, including symlink resolution.
It never guesses a project from its name or switches to a parent checkout.

Select **Architect** to open a new empty chat. Type your first question there.
Desktop can omit empty chats from the sidebar when you switch away. The
terminal prints the `codex://threads/…` link so you can reopen the same chat.
If opening fails, retry that link with `xdg-open` instead of creating a duplicate.
Use **New chat** for ordinary conversations. To see app-server diagnostics,
append `--verbose` when launching a new Architect conversation.

The launcher needs Python 3.11+, the registered `codex://` handler and the
embedded [app-server](https://learn.chatgpt.com/docs/app-server). It reads
the installed profile and checks the prompt, permissions and project before
`thread/start`. It defaults `features.skill_catalog_deltas` to `true` for this
RPC only, respecting an explicit opt-out. It never starts a user turn.
For explicit effort it also sends `model_reasoning_effort` and checks
`reasoningEffort` in the creation response. If unconfirmed, inspect the
returned chat link before proceeding. Do not repeat the launch.

For each built-in, the launcher omits the base file at creation. An active
`model_instructions_file` conflicts with the native base. After naming the
thread, the launcher sends the full role and any extras in one developer
message via `thread/inject_items` with `alwaysInThread`. Custom prompts use
the base file and a profile marker. The launcher waits for successful
injection and server shutdown before opening the link. On failure, a thread
may already exist. Do not repeat creation automatically.

Offline checks with `/usr/lib/chatgpt/resources/codex` 0.180.0-alpha.5.1 and
a mock endpoint verified Architect cold resume and a named subagent with
and without history. Neither child received the retained role. Shared history may
still mention it. Include task limits in every assignment. Recheck these
experimental APIs after Desktop upgrades. A launcher `--check` only checks
configuration and project selection.

### Distribute Architect to Desktop projects

Once the profile is installed, use the same checkout and Codex home that
Desktop uses. Preview the changes, apply them and check the result:

```sh
./install.sh --project-actions --dry-run
./install.sh --project-actions
./install.sh --project-actions --status
```

Run the install command again for newly registered local projects. Default
installation, `--all` and ordinary home cleanup never distribute project actions.
The separate `project_action` entry in the manifest declares the shared
environment, its version and the required home feature. Project discovery uses
the embedded app-server's paginated `project/list` and starts no conversation.

In an existing local Codex chat, press **Ctrl+Shift+P**, type `architect`
and choose **Run: Architect** to open a new chat. The installer checks the
files on disk. Only Desktop can confirm that the command appears.

If the command is missing after installation, wait a few seconds, switch
to a chat in another project, then return to the original chat and search
again. This restored the command on Linux Desktop 26.1212.42035. An open
chat can keep an earlier list of environments until the view reloads.

If the action is still missing, check the selected local environment and
the status output. With Git-based diffs enabled, Desktop can omit the
action when it detects no repository. From the exact Desktop project root,
including outside Git, run the command printed by the installer or
`--project-actions --status`. It selects the launcher and sets `CODEX_HOME`
for that invocation using the same home you passed to the installer.
The shared Desktop action still uses Desktop's own environment.

- Each eligible root gets a symlink at `.codex/environments/environment.toml`.
  Edit [the shared environment](profiles/architect.environment.toml) in this
  repository. Editing it from one project may affect every linked project.
- Git checkouts get a path-specific rule in the local Git exclude file when
  needed. Worktrees can share that file. The installer never edits tracked
  ignore files or stages changes. Non-Git projects only need the symlink.
- The installer preserves existing environments, including inherited ones,
  tracked targets and foreign links. For a project with its own environment,
  add just the action above to the selected environment. The installer skips
  ambiguous roots shared by multiple Desktop projects and redirected parents.
- Installed project links have a separate inventory at
  `$CODEX_HOME/codex-config/project-actions.json`. Use `bin/codex-owner` in
  the Codex home to inspect a managed link. Preview cleanup with
  `./install.sh --project-actions --prune --dry-run`. Drop `--dry-run` to
  remove matching links for projects no longer registered and clean up owned
  exclusion blocks. Review skipped or changed targets manually.

### Profile verification

Use `codex --strict-config --profile architect` and `/debug-config` to verify
the configuration layer on the actual installed version. Verify the prompt
loads and workspace writes are available without broadening permissions. If a
profile or prompt symlink is rejected, inspect the error and use the canonical
source path for a one-off `model_instructions_file` CLI override; do not weaken
symlink safeguards or rewrite personal defaults. Trusted project configuration
and command-line overrides can take precedence over the profile.

This is a behavioral separation, not a security boundary: write access also
makes implementation possible. Other harness instructions and project guidance
still apply. OpenAI cautions that replacing base instructions can degrade model
performance; keep the ordinary profile available for implementation and use
actual design conversations to refine this prompt. See the official
[configuration profiles](https://learn.chatgpt.com/docs/config-file/config-advanced#profiles)
and [configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference).

## Distributed skills

The default install and `--all` install the skills listed in
`skill_distribution.skills` in `codex-features.json`. The list includes
`dead-surface-audit`, `port-by-contract`, and `test-quality-review`.
`cvgen-reference` is available independently from the upstream repository.

Install an individual skill or install the agents with their review skill:

```bash
./install.sh --feature port-by-contract
./install.sh --feature custom-agents
```

The first install that needs one of these three skills uses Git to fetch the pinned commit and
stores it under `.skill-sources/<revision>/` in this checkout. Keep that
directory in place while installed skills link to it. Subsequent installs can
reuse the same revision offline. `--dry-run` previews the links without
fetching. Start a new Codex session to discover newly installed skills.

Edit skill content in [alacasse/skills](https://github.com/alacasse/skills).
To distribute an upstream update, change `skill_distribution.revision` to its
full commit SHA and rerun the installer. To change the selection, edit
`skill_distribution.skills`. Adding a skill upstream alone does not install it.

## Project documentation roots

Global instructions use `docs` as the default documentation root for questions
about project status, plans, decisions, or architecture. A repository can select
a different root without changing tracked files:

```bash
git config --local codex.docs-root project-docs
```

The selector accepts only an existing repository-relative directory whose
resolved path stays inside the repository. Its `AGENTS.md`, when present, is a
documentation index; normally discovered Codex instructions retain their usual
scope and precedence.

## Status and stale managed links

Installed state is recorded under the selected Codex home at:

```text
codex-config/installed-features.json
```

After upgrading to a manifest that removes a feature or one of its links, first
inspect and prune stale managed links:

```bash
./install.sh --status
./install.sh --prune --dry-run
./install.sh --prune
./install.sh
```

Pruning only removes a target that is still a symlink to the exact source
recorded in the previous installed state. Missing targets are reconciled.
Retargeted symlinks and real files are reported and preserved, and the prune
fails before changing anything.

After upgrading `global-instructions` from 2.0.1 to 3.1.0, preview and apply the
managed source migration:

```bash
./install.sh --dry-run
./install.sh
```

The second command safely retargets the previously managed `AGENTS.md` and
installs `bin/codex-owner`. It does not require `--force` while the old link
still matches its recorded source.

## Ownership inspection

Check whether a repository source or installed target is owned by this
configuration:

```bash
./scripts/codex_owner.py ~/.codex/agents/reviewer.toml
./scripts/codex_owner.py --json ~/.codex/AGENTS.md
~/.codex/bin/codex-owner ~/.codex/AGENTS.md
```

The installed command belongs to the default `global-instructions` feature; use
the equivalent path under `CODEX_HOME` when a non-default home is active. The
ownership tool uses the current manifest. Use installer `--status` and `--prune`
for links recorded by an older manifest.

## Subagent model routing

Architect and normal chats keep the personal parent settings
(`gpt-6.3-astra`, high effort, Fast). Native `worker`, `default`, `explorer`
and other unpinned subagents share these defaults in the user's `config.toml`:

```toml
[agents]
default_subagent_model = "gpt-6.3-astra"
default_subagent_reasoning_effort = "medium"
```

Back up the personal file privately and merge only these two keys into the
existing `[agents]` table. The installer leaves `config.toml` alone. Keep the
built-in worker so it retains its native instructions.

Each custom role pins its own model and reasoning effort:

| Role | Model | Effort | Fast request |
| --- | --- | --- | --- |
| `reviewer` | `gpt-6.3-astra` | high | explicit |
| `import_topology_reviewer` | `gpt-6.3-astra` | medium | explicit |
| `codebase_investigator` | `gpt-6.2-sol` | medium | inherited |
| `writer` | `gpt-6.2-sol` | medium | inherited |

Use `fork_turns="none"` with a self-contained brief and no model or effort
override. Full-history forks can inherit the parent's model and effort even
when a custom role is selected.

Register the custom role layers in that same personal config, using the
canonical absolute checkout path reported by `codex-owner`:

```toml
[agents.codebase_investigator]
config_file = "/absolute/checkout/agents/codebase_investigator.toml"

[agents.reviewer]
config_file = "/absolute/checkout/agents/reviewer.toml"

[agents.import_topology_reviewer]
config_file = "/absolute/checkout/agents/import_topology_reviewer.toml"

[agents.writer]
config_file = "/absolute/checkout/agents/writer.toml"
```

Replace `/absolute/checkout` with the resolved repository directory. This is
needed by the desktop CLI `0.159.0-alpha.12.1`: discovery finds the installed
role symlinks, but applying a role from a symlink fails with `Symbolic link loop`.
The native `config_file` declarations refer directly to the regular source
files, preserving the installer's managed symlinks without relaxing filesystem
security. Recheck these paths if the checkout is moved. Keep role
instructions in their source files instead of copying them into personal config.

The parent requests Fast with `service_tier = "priority"`. Native agents,
the investigator and the writer inherit that preference. Both reviewers
keep `service_tier = "fast"`. Leave the parent tier unchanged and omit
`agents.default_subagent_service_tier`.

The investigator and both reviewers declare `sandbox_mode = "read-only"` and
`approval_policy = "never"`. They should report findings and blocked checks
without writing or escalating. On Desktop CLI `0.179.0-alpha.5.1`, observed
turns inherited workspace write access and on-request approvals despite those
declarations. Check effective permissions before relying on isolation.
Native workers retain their parent's permissions.

Install or upgrade the role files through the existing path:

```bash
./install.sh --feature custom-agents --dry-run
./install.sh --feature custom-agents
```

The feature neither activates notifications nor changes principal settings.
Start a new session after changing defaults. Existing threads retain their
session selections. This policy governs named subagents, not `/review` or
`codex review`; it does not set `review_model` or change the separate approval
reviewer configured by `approvals_reviewer`.

Confirm the selected models are available to the signed-in account before adopting the
policy elsewhere; do not silently substitute an unavailable model. Fast is a
requested tier (`fast` normalizes to `priority`), not proof of the tier served
by the backend or a latency guarantee. See the official
[subagent configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents),
[configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
and [profile limitations](https://learn.chatgpt.com/docs/config-file/config-advanced#profiles).

## GitHub tracker setup

Check the triage and Wayfinder label adapter against an explicit repository:

```bash
./scripts/setup_github_labels.py --repo alacasse/codex-config
```

`--apply` creates only missing labels with approved metadata and never edits an
existing same-name label. It changes external GitHub state and should be run
only after the reported operations are approved.

## Completion notification hook (disabled)

The `agent-notifications` feature installs the notification implementation and
an active `hooks.json` that does not register a `Stop` hook. The former
registration remains in `hooks/agent_done_hooks.example.json` as an explicit
reference if completion notifications are intentionally restored later:

```bash
./install.sh --feature agent-notifications
```

See `hooks/README.md` for backend configuration.

## Development validation

```bash
UV_CACHE_DIR=/tmp/codex-config-uv-cache uv run --frozen pytest -q
UV_CACHE_DIR=/tmp/codex-config-uv-cache uv run --frozen ruff check scripts hooks tests
UV_CACHE_DIR=/tmp/codex-config-uv-cache uv run --frozen basedpyright
git diff --check
```

Never point validation installs at the real active Codex home.
