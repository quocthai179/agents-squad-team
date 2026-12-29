# Agents Squad Team 🧑‍💻🤖

![Agents Squad Team — 16 specialized agents and 14 workflow commands for Claude Code](assets/marketing/hero-banner.png)

A plugin for **Claude Code** and **OpenAI Codex** that gives you a development squad of **18 specialized agents** (one coordinating lead and 17 specialists) and **19 workflow commands** covering the software development lifecycle: requirements → design → task planning → implementation → testing → review → security → performance → database migrations → release → incident response → dependency upgrades. It also includes an agent that audits the squad itself, and a way to make the squad **learn each project's own rules and agents** without changing the plugin.

## Meet the squad

![One orchestrator and 15 specialists sharing artifacts and handoffs through the .squad directory](assets/marketing/specialists-shared-context.png)

*The illustration shows a selection of roles. The full roster is listed below.*

| Agent | Role | When to use it | Permissions |
|---|---|---|---|
| 🟣 `orchestrator` | Tech lead / coordinator | Ambiguous or multi-step requests that require several roles to work together | Full access (inherited) |
| 🩵 `business-analyst` | Business analyst | Clarify requirements, write user stories and acceptance criteria (Given/When/Then) | Read + write documentation |
| 🟡 `project-manager` | PM / Scrum master | Break down tasks, estimate work, track dependencies, maintain `TASKS.md`, prepare standups, and identify risks | Read + write documentation + read-only Git |
| 🔵 `architect` | Software architect | Design modules, APIs, and data models; write ADRs; compare technologies | Read + write design documentation |
| 🟢 `developer` | Senior full-stack developer | Implement features, refactor, fix bugs, and write unit tests; create a requirements checklist before coding and mark each item ✅/❌/⏭ with evidence | Read/write code + run commands |
| 🟠 `qa-engineer` | QA / test automation | Plan tests, write and run unit/integration/end-to-end tests, and report bugs | Read/write tests + run commands |
| 🔴 `code-reviewer` | Code reviewer | Review diffs before merging for correctness, performance, test coverage, and more | **Read-only** |
| 🩷 `debugger` | Debugging specialist | Investigate errors, stack traces, failing or flaky tests, and “works locally but fails in CI” problems | Read/write code + run commands |
| 🩵 `devops-engineer` | DevOps engineer | Work on CI/CD, Docker, Kubernetes, Terraform, and deployment checklists | Read/write configuration + run commands |
| 🔴 `security-auditor` | Security auditor | Audit OWASP/CWE issues, secrets, authorization, and vulnerable dependencies | **Read-only** |
| 🟡 `performance-engineer` | Performance specialist | Investigate slow queries, N+1 queries, missing indexes, locks, and connection pools; Kafka/RabbitMQ lag, incorrect ack/nack/commit handling, redelivery loops, and rebalances; profile CPU/memory; **build tools to simulate sudden load spikes** with the `load-simulation` skill | Read/write code + run commands (measure before/after) |
| 🟢 `database-engineer` | Database engineer | Plan zero-downtime schema/data changes (expand → migrate → contract), assess locks on large tables, batch backfills, rollbacks, and migration reviews (Flyway, Liquibase, Alembic, Prisma, and more) | Read/write migrations + run commands (local databases only) |
| 🔴 `sre-incident-responder` | SRE / incident responder | Handle production outages or degradation: assess severity, identify triggering changes, propose mitigations, maintain timelines and status updates, write postmortems, and work on SLOs, alerts, and runbooks | Read-only in production; every production change requires your approval |
| 🟠 `dependency-upgrader` | Dependency upgrade specialist | Upgrade Spring Boot 2→3, Java 17→21, Node, Python, React, and more; patch CVEs; follow migration guides; use OpenRewrite/codemods; upgrade incrementally with tests | Read/write code + run commands |
| 🔵 `tech-writer` | Technical writer | Write READMEs, API documentation, CHANGELOGs, runbooks, and guides | Read + write documentation |
| 🩵 `squad-auditor` | Squad auditor (engineering manager + AI workflow coach) | Audit the squad itself (`dev-squad`, `lab`) using real work history to identify missing, weak, redundant, or overlapping agents and recommend actions | Write only to `.squad/audit/`; never modifies the squad automatically |
| 🩷 `ui-engineer` | UI engineer | Build UI (pages, components, forms, tables, dialogs, responsive layouts, dark mode) **inside the project's design system** (`.squad/ui/DESIGN.md`), covering loading/empty/error states and WCAG 2.2 AA, and **verify it in a real browser** (screenshots and axe) before handing off | Read/write code + run commands + browser |
| 🟣 `design-reviewer` | Design reviewer | Review the **running UI** against DESIGN.md: interaction, responsiveness, visual polish, accessibility, state robustness and console health. Findings are rated Blocker/High/Medium/Nit with screenshot evidence. Part of the review gate when a diff touches UI | **Read-only** + browser |

Every agent:

- Reads the codebase and follows the project's existing conventions.
- Responds in **your language** (for example, Vietnamese in → Vietnamese out), while keeping code and identifiers in English.
- Saves artifacts in the shared `.squad/` directory so the next agent can continue with the right context.
- Ends with a **Handoff** block containing status, artifacts, the next agent, and risks.

## Workflow commands

![Feature workflow: clarify requirements, design, plan tasks, implement, test, review, document, and close tasks](assets/marketing/feature-workflow.png)

*Overview of `/dev-squad:feature`: failed QA checks return to implementation and testing; security auditing applies when relevant to the feature. The picture predates the plan approval step, which sits between planning and implementation.*

| Command | Pipeline |
|---|---|
| `/dev-squad:squad <request>` | The orchestrator analyzes the request, plans the work, and delegates to the appropriate agents |
| `/dev-squad:feature <description>` | BA → Architect → PM cuts the work into small slices → **you approve the plan** → per slice: Developer → QA (repeat until PASS) → Reviewer ∥ Security → Tech writer |
| `/dev-squad:bugfix <bug>` | Debugger → (Developer) → QA regression tests → Reviewer |
| `/dev-squad:hotfix <bug> [--base <branch>] [--level release\|prod]` | **Surgical fix** for a release blocker or production patch: Debugger proves the root cause and writes a **fix plan** (no code) → **you approve the plan** → Developer changes only the approved edits, one reason per hunk → `diff_guard` → QA regression test → Review (out-of-plan hunks block) → `REVIEW-PACKET.md` |
| `/dev-squad:review [MR/PR URL \| !iid \| branch \| range]` | Code reviewer ∥ Security auditor run in parallel and produce a merged report; accepts MR/PR URLs or numbers; always saves the merged report to a fixed path (`.squad/reports/review-mr-<id>.md` for an MR/PR); concludes with READY TO PUSH / NOT READY |
| `/dev-squad:commit-msg [context]` | Drafts a commit message from the staged diff using the repository's style; extracts the ticket ID from the branch name and **warns about mismatched ticket IDs**, including in unpushed commits; commits only after your confirmation |
| `/dev-squad:brief [audience]` | Produces a fixed-format summary of no more than 250 words for a manager who understands programming but does not read the code: summary, problem, work completed, evidence-backed results, risks, decisions needed, and next steps |
| `/dev-squad:ui <UI request>` | `ui-init` if there is no DESIGN.md → (BA) → **you approve the plan** when behaviour changes → **UI engineer** builds and verifies in a browser → **Design reviewer** ∥ Code reviewer → QA adds visual/a11y tests |
| `/dev-squad:ui-init [app]` | Scans the frontend repo and generates `.squad/ui/DESIGN.md`: stack, tokens, fonts, dark mode, existing components, routes, patterns, do/don't |
| `/dev-squad:adopt [refresh\|check]` | Learns the project's own harness (CLAUDE.md, AGENTS.md, Cursor/Copilot rules, its own `.claude/agents`, commands, skills, hooks) into `.squad/project/`; you resolve conflicts and approve; a hook then hands it to every squad agent. **No plugin changes** |
| `/dev-squad:ui-setup [focus]` | Checks what the machine and repo already have (Playwright, Chromium, axe-core, Storybook, MCP servers) and suggests what is missing; **never installs anything** |
| `/dev-squad:sprint-plan <goal>` | BA → (Architect) → PM; creates the board at `.squad/TASKS.md` |
| `/dev-squad:standup [time range]` | PM summarizes the Git log and task board |
| `/dev-squad:ship [version]` | DevOps ∥ Security ∥ QA ∥ DB engineer (migration review) → Tech writer → GO / NO-GO |
| `/dev-squad:db-change <change>` | DB engineer plans a zero-downtime migration → you approve → DB engineer ∥ Developer → QA tests migration up/down → Reviewer ∥ DB engineer → rollout notes |
| `/dev-squad:incident <incident>` | SRE assesses the incident and proposes mitigations → you approve → root cause investigation (Debugger / Perf / DB / DevOps) → fix → postmortem → PM creates action items |
| `/dev-squad:upgrade <target>` | Upgrader inventories dependencies and prepares a plan → you approve → incremental upgrades with tests → QA ∥ Security ∥ Perf → Reviewer → CHANGELOG |
| `/dev-squad:audit [dev-squad\|lab\|both] [time range]` | Asks up to three questions → Squad auditor reads transcripts, `.squad/`, `research/`, Git history, and agent definitions → evidence-backed report + draft agents → you choose what to adopt |
| `/dev-squad:perf <problem>` | Performance engineer measures a baseline and identifies bottlenecks → Developer fixes them → QA ∥ before/after measurements → Reviewer |

The `squad-playbook` skill also helps Claude choose the right agents when you say something like *“use the squad to…”*.

## `load-simulation` skill — reproduce sudden load spikes

Many performance incidents occur when traffic **rises suddenly**: a campaign launches, scheduled jobs coincide with peak traffic, retries cascade, a consumer restarts with a large backlog, or a deployment flushes the cache. This skill is preloaded for `performance-engineer` and `sre-incident-responder` (you can also invoke it directly with `/dev-squad:load-simulation`). It helps agents **build tools that reproduce the incident** inside your project at `.squad/perf/<scenario>/`, then compare measurements before and after a fix.

| Tool | What it simulates | Requirements |
|---|---|---|
| `db_burst.py` | Bursts of queries against PostgreSQL/MySQL/SQLite: connection pool exhaustion, slow concurrent queries, hot-row locks, long transactions, and connection storms; monitors `pg_stat_activity` every second | `psycopg[binary]` / `pymysql` |
| `http_burst.py` | Sudden HTTP traffic spikes, weighted endpoint mixes, cache stampedes, keep-alive traffic, or connection storms | Standard library only |
| `kafka_burst.py` | `produce` bursts (acks, batching, compression, sync/async, skewed keys → hot partitions, poison messages); `consume` simulates slow consumers, endless nack/seek retries, DLQs, commit strategies, and exceeding `max.poll.interval.ms`; `lag` monitors consumer lag | `confluent-kafka` |
| `spike_http.js` | A k6 template for HTTP spikes reaching thousands of requests per second | `k6` |
| `loadkit.py` | A shared engine for building additional tools (gRPC, Redis, MongoDB, RabbitMQ, and more) | Standard library only |

Key features:

- **Open-model load generation**: requests arrive on a schedule, like real traffic. Latency is measured from the *scheduled send time*, including time waiting for pools or workers, to avoid coordinated omission.
- **Load shapes**: `spike`, `burst`, `ramp`, `step`, `constant`, or custom profiles such as `--profile "30s:10,1s:10->800,60s:800,30s:10"`.
- **Skewed key distributions** with `{{zipf:N:S}}` to simulate hot keys and hot rows.
- **Per-phase reporting** for baseline / spike / recovery (p50/p95/p99, service time, drops), with diagnostic suggestions and JSON output.
- **Safe defaults**: rejects non-local hosts; database access is read-only unless `--allow-write` is set; tokens are not saved in reports.
- A catalog of **18 common incident scenarios**, including reproduction commands and fixes (`references/scenarios.md`).

Examples:

```bash
# Query without an index: baseline of 5 queries/s, then a spike to 600 queries/s
python db_burst.py --dsn postgresql://app:app@localhost/app --pool 10 --observe \
  --query "SELECT * FROM orders WHERE customer_id = {{randint:1:50000}}" --shape spike --base 5 --peak 600

# Poison message + nack/seek retries stall a partition; compare bounded retries + DLQ
python kafka_burst.py produce --topic perf-payments --profile "4s:2500" --poison-every 3000
python kafka_burst.py consume --topic perf-payments --group sim --on-error retry-seek --duration 30s
python kafka_burst.py consume --topic perf-payments --group sim2 --on-error dlq --max-retries 3
```

Recorded test results on PostgreSQL 16 (600,000-row table, pool size 10, spike of 600 queries/s):

| Phase | Before adding an index (p95) | After adding an index (p95) |
|---|---|---|
| Baseline: 5 queries/s | 23 ms | 4.1 ms |
| Spike: 600 queries/s | 15,710 ms; 835 requests dropped | 1.2 ms; 0 drops |
| Recovery: 5 queries/s | 15,317 ms (not yet recovered) | 5.2 ms |

## UI: design system, eyes and design review

The squad applies the three techniques that teams getting good UI from AI rely on most:

1. **Narrow the choice space** (the way v0 pins shadcn/ui and design tokens).
   - `/dev-squad:ui-init` (the `ui-context` skill) scans the repo and generates `.squad/ui/DESIGN.md`: framework, component library, design tokens (CSS variables, Tailwind v4 `@theme`, Tailwind config), `next/font` fonts, dark mode, **the list of existing components** and routes.
   - Every UI task reads this file and **reuses existing components and tokens before writing new ones**.
2. **Give the agent eyes** (the `visual-verify` skill and its `ui_check.mjs` script, using Playwright and axe-core). For every route × viewport (375/768/1440) × theme (light/dark) the script:
   - takes a screenshot and records an ARIA snapshot;
   - collects console/JS errors and failed requests;
   - detects **horizontal overflow** and names the elements causing it;
   - runs **axe-core WCAG 2.2 AA**;
   - writes `report.md` and `report.json`, with exit codes for CI.

   It treats the page under test as untrusted: login headers only go to the base origin, the top-level page may not leave that origin, and evidence from a page that moved is never kept.

   Rule: **a UI change is not done without screenshot evidence**; if the check cannot run, the agent must say "not visually verified".
3. **Review design on the running UI.**
   - `design-reviewer` reviews in phases and attaches evidence to every finding.
   - `/dev-squad:review` adds this reviewer automatically when a diff touches UI files. **Design Blocker/High findings are blocking** in the review gate.

In addition:
- `qa-engineer` locks results in with `toHaveScreenshot` baselines and `@axe-core/playwright`; `devops-engineer` has CI templates (GitHub Actions and GitLab, using the Playwright image).
- `ui-engineer` has a **new-product mode**: it commits to an aesthetic direction before coding, to avoid the generic "AI slop" look (Inter, purple gradients). For existing products, consistency wins.
- Optional integrations (Playwright MCP, Chrome DevTools MCP, Figma Dev Mode MCP with Code Connect, Storybook MCP, Chromatic/Argos) are covered by `/dev-squad:ui-setup`. They are **off by default**, because MCP servers cost context.

```bash
# quick try on your project (needs playwright + axe-core; ask before installing)
python3 plugins/dev-squad/skills/ui-context/scripts/scan_ui.py --md .squad/ui/DESIGN.md
node plugins/dev-squad/skills/visual-verify/scripts/ui_check.mjs --base-url http://127.0.0.1:3000 --routes /,/settings --themes light,dark
```

## Working alongside each project's own harness: `/dev-squad:adopt`

Many projects already have their own `CLAUDE.md`, `AGENTS.md`, Cursor/Copilot rules, and sometimes their own agent team in `.claude/agents/`. Copying that into the squad's agent files would fork the plugin and conflict with every update. Instead, the knowledge lives **in the project** as data, and the plugin only has one generic hook:

```text
<project>/.squad/project/
├── PROJECT.md          # commands, rules, conventions, review/release, glossary, conflicts (each rule with Source: file:line)
├── agents.md           # project agents ↔ squad: consult-before | run-alongside | replaces | ignore
├── overlays/<agent>.md # extra rules for one squad agent, e.g. overlays/code-reviewer.md = the team's review checklist
└── sources.lock.json   # hashes of the sources, so stale packs are detected
```

1. `/dev-squad:adopt` runs `scan_harness.py` (read-only): instruction files at any depth, the project's agents/commands/skills/rules, hook events and MCP server names (never their commands, rules or secrets), PR templates, CODEOWNERS, CI, and `package.json`/`Makefile`/`justfile` targets. It flags **conflict hints** such as "push straight to main" or `--no-verify`.
2. The main session drafts the pack, asks you about each conflict, and writes it only after you approve. `adopt refresh` re-learns only the sources that changed; `adopt check` reports drift.
3. The plugin hook (`hooks/hooks.json`) hands the pack out automatically: at **SessionStart** to the main session (with a drift warning), and at **SubagentStart** to each `dev-squad:*` agent (`PROJECT.md` + its own overlay). Reviewers only get a pointer and read the pack from the base branch. None of the 18 agent files reads it explicitly, so updating the plugin never conflicts with a project's pack.
   - **Trust on first use:** the hook loads a pack only after its exact content was approved on your machine (`/dev-squad:adopt` does it at the end; teammates run `/dev-squad:adopt approve`). A changed pack, a freshly cloned repo or a branch under review gets no pack until someone approves it again.
4. **Precedence:** the squad's safety rules (review gate, never push, untrusted data, severities) → the task brief → the project pack → the squad's defaults. A pack can tighten the squad's rules, never loosen them. A project agent can join the review gate only as `run-alongside`; it never replaces `code-reviewer`, `security-auditor` or `design-reviewer`.
5. **Storage:** commit `.squad/project/` to share it with the team; for someone else's repo, add `.squad/` to `.git/info/exclude` (local only); or point `DEV_SQUAD_PROJECT_DIR` to a pack outside the repo. `DEV_SQUAD_PROJECT_CONTEXT=off` turns the hook off.

## Hotfix mode: `/dev-squad:hotfix` and the `surgical-change` skill

Late in a release or when patching production, AI agents tend to "improve" things nobody asked about: renames, reformatting, refactors, cleanups. The diff grows and the reviewer can no longer tell which lines fix the bug. Hotfix mode keeps the change inside a scope **you approve before any code is written**, and makes every changed line explain itself.

- **The fix plan is the contract.** `debugger` reproduces the bug, proves the root cause, writes a failing regression test, and writes `.squad/hotfix/<slug>/fix-plan.md` + `fix-plan.json`: which files and symbols to change, why, the blast radius (every caller), local fix vs root fix, rollback. No production code until you approve it.
- **Scope, not a line budget.** There is no fixed line limit: a limit measures the wrong thing and tempts the agent to cram logic or drop error handling. What is enforced is the scope: files outside the plan, new non-test files, deleted or renamed files, formatting-only hunks, and dependency/migration/CI/config changes are violations. Size is compared with the plan's estimate and reported as a warning only.
- **One reason per hunk.** `developer` (in `Mode: surgical`) writes `hunks.md`: every hunk with its plan edit ID, why the fix needs it, and the risk. Anything else it notices goes to `deferred.md` instead of the diff.
- **`diff_guard.py`** (stdlib only) checks the diff against the plan and `hunks.md`. When you approve the plan, the main session records the plan's sha256; a plan edited after approval fails the guard. Exit 1 means a violation: revert the hunk or approve a plan v2. Before a push it runs with `--committed` on the exact commit being pushed (clean tree, exactly one commit since the base, base-to-HEAD), because a working-tree check cannot see what was staged or committed earlier; it also lists the git hooks and push config that the push will use, for you to check, and the push itself is `git push --no-follow-tags origin <sha>:refs/heads/<branch>`. It also runs on a saved diff (`--diff-file`), so it can run in CI. It checks files and hunks, not symbols; the reviewer checks those.
- **Starts clean, never wipes your work.** The hotfix runs on a branch or worktree created from the base; if you have uncommitted work there, the squad stops and asks. Agents revert only their own hunks, never with `reset --hard`, `clean` or `stash`.
- **Two levels.** `release` lets you approve a dependency, migration, CI or config change in the plan (`allow`). `prod` forbids them and prefers the narrowest fix at the failing path, deferring a root fix in shared code.
- **Review packet.** `REVIEW-PACKET.md` gives the reviewer the root cause, the hunk-by-hunk table, the blast radius, what was deliberately not changed, the guard and test results, and rollback/backport notes.

```bash
/dev-squad:hotfix  Checkout returns 500 when the cart has a 100% discount --base release/2.3 --level prod
```

The ideas come from studying [ponytail](https://github.com/DietrichGebert/ponytail) (reuse before writing, list every caller, report what was skipped, mark deliberate shortcuts) and the "surgical changes" rules in [andrej-karpathy-skills](https://github.com/forrestchang/andrej-karpathy-skills) (every changed line traces to the request, do not delete pre-existing dead code). Ponytail optimises for writing little code; hotfix mode optimises for changing little code. That is why it never asks for cleanups and defers root fixes in shared code during a production patch.

## Three safeguards: approved plan, independent review, measured results

- **You approve the plan before any code is written.** `/dev-squad:feature`, `/dev-squad:ui` for new behaviour, and any feature run through `/dev-squad:squad` stop after requirements, design and planning. The squad shows the acceptance criteria, what is out of scope, the assumptions, the hard-to-reverse decisions and the slices, and waits for your answer. Each slice can be merged alone and is built, tested and reviewed before the next one starts. Say "don't stop for approval" to skip this stop for one request: the squad still shows the plan, then continues. It never skips the push confirmation, a hotfix plan approval or a destructive database step.
- **Reviewers never see the author's reasoning.** `code-reviewer`, `security-auditor` and `design-reviewer` get the diff and the intent (requirements, approved design, reported symptom). They do not get the author's summary, checklist, claimed test results or explanation of why the change is safe. This is a prompt rule, not a technical lock: reviewers have Bash, so they could still read such a file.
- **The squad is measured on real tasks.** The `task-metrics` skill logs when a task starts, waits for you, is sent back and finishes, plus defects found later. Log tasks you do without the squad too (`--mode solo`), otherwise there is nothing to compare with:

```bash
python3 plugins/dev-squad/skills/task-metrics/scripts/task_log.py start fix-login --type bugfix --size S --mode solo
python3 plugins/dev-squad/skills/task-metrics/scripts/task_log.py finish fix-login
python3 plugins/dev-squad/skills/task-metrics/scripts/task_log.py report --days 30
```

The report shows active time (without the time spent waiting for you), rework and escaped defects. It compares squad and solo only within one task type, and only with at least 5 finished tasks on each side. The log lives inside the repository's git directory, so it stays on your machine and is never committed. In a cloud session it disappears with the container unless you set `DEV_SQUAD_METRICS_DIR` to a persistent folder.

## `squad-auditor` agent — audit the squad itself

This agent acts as an engineering manager and AI workflow coach. It audits the squads (`dev-squad`, `lab`) using **real work history**:

1. **Gather evidence** in the following order, stating which sources are accessible and which have “no data”:
   - Claude Code transcripts (`~/.claude/projects/**/*.jsonl`, including subagent transcripts).
   - `.squad/` and `research/` (TASKS, reports, incidents, LESSONS, squad-issues, retro).
   - Git history.
   - Existing agent, skill, and command definitions.
2. **Build a work inventory** and look for signs that an agent is missing:
   - Manual work repeated at least three times.
   - Long prompts rewritten from scratch.
   - Outputs corrected immediately after an agent runs.
   - Instructions repeated across sessions.
   - Handoffs copied and pasted manually.
   - Agents that are never invoked.
   - Frequently skipped steps, such as testing or review.
   - Domain-specific work, such as SNMP/MIB, Quarkus, or OVNG.
3. **Assess each agent** (keep / revise prompt / revise description / merge / remove) and **propose up to five new agents**. Each proposal needs at least two real examples and a draft agent file. The auditor then **challenges its own proposals** to avoid unnecessary squad growth.
4. **Write a report** to `.squad/audit/<date>/squad-audit.md`: TL;DR, an action plan (quick wins, this week, this month), and metrics to revisit after 2–4 weeks.

The agent uses the `squad-audit` skill, which includes `mine_transcripts.py`. This script uses only the standard library, runs locally, automatically redacts secrets and email addresses, and attaches a `file:line` source to every finding. Use `--show=<ref>` to inspect the context before citing a finding.

```bash
python plugins/dev-squad/skills/squad-audit/scripts/mine_transcripts.py --days 30 --scope dev-squad --scope lab --md usage.md
```

> The agent only makes recommendations; it never changes agent, skill, or command definitions automatically. The `evidence/` directory contains redacted conversation excerpts, so add `.squad/audit/*/evidence/` to `.gitignore`. Conversations on claude.ai are marked as “no data” unless you export them to a local file.

## Installation

### Option 1 — install through the marketplace (recommended)

In Claude Code:

```text
/plugin marketplace add quocthai179/agents-squad-team
/plugin install dev-squad@agents-squad-team
```

Restart the session afterward, or run `/reload-plugins` if your version of Claude Code supports it.

### Option 2 — load directly from a local directory (development / testing)

```bash
git clone https://github.com/quocthai179/agents-squad-team.git
claude --plugin-dir ./agents-squad-team/plugins/dev-squad
```

### Option 3 — enable for the whole team through the repository's `.claude/settings.json`

```json
{
  "extraKnownMarketplaces": {
    "agents-squad-team": {
      "source": { "source": "github", "repo": "quocthai179/agents-squad-team" }
    }
  },
  "enabledPlugins": {
    "dev-squad@agents-squad-team": true
  }
}
```

## Using the squad on OpenAI Codex

The same plugin works in Codex. Tested with Codex CLI 0.180.0:

```bash
codex plugin marketplace add quocthai179/agents-squad-team
codex plugin add dev-squad@agents-squad-team
```

Then, inside Codex:

1. Run `$dev-squad:codex-setup`. Codex plugins cannot ship custom agents, so this copies the 17 specialists to `~/.codex/agents/`. Run it again after every plugin update.
2. Open `/hooks` and trust the two dev-squad hooks, if you use project context packs. Untrusted hooks do not run.
3. Start a new session and use the workflows as skills: `/dev-squad:review` becomes `$dev-squad:review`, `/dev-squad:feature` becomes `$dev-squad:feature`, and so on.

To update: `codex plugin marketplace upgrade agents-squad-team`, then `codex plugin add dev-squad@agents-squad-team`, then `$dev-squad:codex-setup` again. To remove: ask `$dev-squad:codex-setup` to uninstall the agents **first**, then run `codex plugin remove dev-squad@agents-squad-team`. Agent files that you edited or copied are never overwritten or deleted.

What is different on Codex:

- **The orchestrator is not a separate agent.** Codex sub-agents cannot spawn agents, so the main session coordinates (`$dev-squad:squad`).
- **Read-only agents are read-only by instruction only.** Codex 0.180 runs sub-agents in the session's own sandbox and ignores `sandbox_mode` in an agent file. The workflows therefore compare the repository before and after reviewers run (`tree_state.py`: commits, index, tracked and untracked files, Git config and hooks). Git-ignored files and anything outside the repository are not compared.
- **A project's `.codex/` can replace or steer squad agents** without any notice. Every workflow that uses agents first runs `install_agents.py --check`, which reports project files that redefine a squad role, set any Codex option not known to be harmless, or cannot be verified. MCP servers and `AGENTS.md` are treated as ordinary project content. This lowers the risk but cannot remove it: Codex loads agents when the session starts. **Review untrusted branches from a session started on a trusted checkout**, and start a new session after switching branches.
- **Agents use your session's model.** The `opus`/`sonnet` choices apply to Claude Code only.
- **Not covered:** `$dev-squad:audit` reads Claude Code transcripts, not Codex history, and a project's `.claude/agents/` cannot be launched.
- **ChatGPT on the web is not a tested target.** The workflows need a repository, a shell and sub-agents.

## Usage

**Delegate an entire workflow with a command:**

```text
/dev-squad:feature Add email-based password resets with links that expire after 30 minutes
/dev-squad:bugfix  TypeError: Cannot read properties of undefined (reading 'id') in OrderService.create
/dev-squad:review  origin/main...HEAD
/dev-squad:sprint-plan Build an inventory management module with a capacity of 30 points
/dev-squad:perf    Consumer lag on order-events keeps growing, with repeated nacks at the same offset
/dev-squad:perf    API GET /orders p95 = 2s, target 300ms
/dev-squad:perf    The system slows down during flash sales; build a spike simulator to reproduce it
/dev-squad:db-change  Add a NOT NULL tenant_id column to orders (80 million rows), with zero downtime
/dev-squad:incident   Checkout started returning 5xx at 14:05 UTC, immediately after deploying v2.3.1
/dev-squad:upgrade    Spring Boot 2.7 → 3.3 and Java 17 → 21
```

**Invoke a specific agent:**

```text
Use the business-analyst agent to write user stories for a PDF export feature
@dev-squad:qa-engineer write tests for src/services/payment.ts
```

**Use the orchestrator as the main agent for the entire session**, allowing it to spawn other agents:

```bash
claude --agent dev-squad:orchestrator
```

> ℹ️ In Claude Code, a subagent cannot invoke other subagents. Multi-agent orchestration therefore runs in the main session through `/dev-squad:*` commands, or by running the orchestrator as the main agent as shown above. If invoked as a subagent, the orchestrator returns a plan and a brief for each step for the main session to execute.

## Shared workspace: `.squad/`

Agents exchange files so the next agent has the context it needs:

```text
.squad/
├── requirements/<feature>.md        # business-analyst
├── design/<feature>.md              # architect
├── adr/0001-<decision>.md            # architect
├── TASKS.md                         # project-manager: source of truth for tasks
├── perf/<scenario>/                 # performance-engineer: reusable load simulation tools
├── tmp/                             # developer: temporary scripts and logs (automatically gitignored)
├── project/                         # /adopt: the project's own rules and agent map, handed to every agent by the hook
├── LESSONS.md                       # shared lessons: every agent reads; write-enabled agents contribute
├── ui/DESIGN.md                     # UI contract (commit it); ui/shots/ and ui/inventory.json are not committed
├── hotfix/<slug>/                   # /hotfix: fix-plan.md/.json, hunks.md, deferred.md, guard.md, REVIEW-PACKET.md
├── incidents/<date>-<slug>/         # sre-incident-responder: timeline, postmortem
├── audit/<date>/                    # squad-auditor: squad-audit.md, drafts/, evidence/
└── reports/<date>-<type>-<slug>.md   # qa / review / security / debug / perf / upgrade
```

You can commit `.squad/` to share planning history with your team, or add it to `.gitignore` for personal use.

## Squad working conventions

- **Review gate before every push or MR/PR**, including branch pushes, tag pushes, and opening or updating an MR/PR:
  1. Run `/dev-squad:review`.
  2. Fix every *blocking* finding (🔴 from `code-reviewer`, Critical/High from `security-auditor`, Blocker/High from `design-reviewer` when the diff touches UI), or explicitly approve deferring each finding.
  3. `/review` always ends with **READY TO PUSH** or **NOT READY**. Push only after your confirmation.

  The rule is defined centrally in the `squad-playbook` skill; workflow commands refer to it. Every agent with Bash access follows the **never push automatically** rule. Only the main session may push, after your confirmation.
- **`developer`:**
  - Create a **requirements checklist** (R/C/V) before coding, and report each item as ✅/❌/⏭ with evidence.
  - **Never wait using `sleep`, polling loops, or Monitor.** Run builds and tests in the foreground with an explicit `timeout` (up to 10 minutes). Save logs to a file and inspect only the errors. Practical testing showed that subagents did not receive background-completion notifications, which caused builds to run twice.
  - Only commands expected to take more than 10 minutes may run in the background. Hand them off with the command, log path, and an “unverified” status. The main session can still run background commands because it receives completion notifications.
  - Put long scripts (more than approximately 15 lines) or scripts with complex quoting in `.squad/tmp/`, then execute them by path.
  - Create `.squad/tmp/` with its own `.gitignore` before writing temporary files. Keep secrets out of temporary scripts and treat logs as sensitive. Before any image build (`docker build`, `buildx`, `compose build`, `podman`, and similar tools), verify that `.dockerignore` excludes `.squad/`.

- **Working contract** for every agent and command:
  - Do not fabricate information. **Ask** when missing information could change the result (up to three questions; `Status: needs-input`). Mark minor assumptions as `ASSUMPTION:`.
  - Every handoff includes **`User actions`**, and every command's final summary ends with **“User actions”** (or its equivalent in the user's language).
  - `Status:` accepts only `done | blocked | needs-input`; put verdicts in the report.
- **Shared lessons in `.squad/LESSONS.md`:** every agent reads them before starting, then write-enabled agents add root causes, environment quirks, and recurring pitfalls. Keep each lesson short, evidence-backed, and free of secrets; see the format in the `squad-playbook` skill.
- **Clear agent boundaries:**
  - `code-reviewer` reviews diffs only.
  - `qa-engineer` writes automated tests in code. Manual or browser-based tests in the lab environment belong to the separate UI test squad.
  - `orchestrator` runs only as the main agent or through `/dev-squad:squad`.
  - `performance-engineer` also handles requests to test real performance or increase load until timeouts occur.
  - `sre-incident-responder` also handles pod restarts, crash loops, and OOMKilled incidents, and **always writes a postmortem** to `.squad/incidents/`.

## Customization

- **Models:** each agent declares `model` in its frontmatter. `architect`, `security-auditor`, `performance-engineer`, `database-engineer`, and `sre-incident-responder` use `opus`; `orchestrator` uses `inherit`; the others use `sonnet`. Choose `opus`, `sonnet`, `haiku`, or `inherit` to match your budget.
- **Tool permissions:** edit the `tools` field. `code-reviewer` and `security-auditor` deliberately lack `Write`/`Edit` access to enforce read-only behavior.
- **Add an agent:** create `plugins/dev-squad/agents/<name>.md` using an existing agent as a template, then add it to the roster in `orchestrator.md` and `skills/squad-playbook/SKILL.md`.
- **Adjust an agent for one project:** prefer `.squad/project/overlays/<agent>.md` (see `/dev-squad:adopt`): the agent keeps receiving plugin updates. Copying its file to the project's `.claude/agents/` also works, but forks the agent.

## Repository layout

```text
agents-squad-team/
├── .claude-plugin/marketplace.json     # marketplace definition
├── .github/workflows/validate.yml      # CI: plugin validation + unit tests
├── scripts/build_codex.py             # generates the Codex files from agents/ and commands/
├── tests/                             # unit tests: load simulation, transcript miner, task log, scan_ui, ui_check, diff guard, project context, prompt lint
└── plugins/dev-squad/
    ├── .claude-plugin/plugin.json      # plugin manifest
    ├── .codex-plugin/plugin.json       # Codex manifest (generated)
    ├── codex/                          # Codex agents and command skills (generated) + skills/codex-setup/ (hand-written)
    ├── agents/                         # 18 agents
    ├── commands/                       # 19 workflow commands
    ├── hooks/hooks.json                # SessionStart/SubagentStart: hand out the project context pack
    ├── evals/                          # behaviour evals for `claude plugin eval` (UI routing, design review, hotfix scope, plan approval, independent review)
    └── skills/
        ├── squad-playbook/SKILL.md     # orchestration playbook
        ├── squad-audit/                # audit skill + scripts/mine_transcripts.py
        ├── task-metrics/               # task log skill + scripts/task_log.py
        ├── project-context/            # /adopt skill + scripts/scan_harness.py, inject_context.py
        ├── ui-context/                 # DESIGN.md skill + scripts/scan_ui.py
        ├── surgical-change/            # hotfix rules + scripts/diff_guard.py
        ├── visual-verify/              # browser verification skill + scripts/ui_check.mjs + references/ (CI, integrations)
        └── load-simulation/            # sudden load spike simulation
            ├── SKILL.md
            ├── references/scenarios.md # 18 incident scenarios with reproduction steps
            └── scripts/                # loadkit, db_burst, http_burst, kafka_burst, spike_http.js
```

## Validation

```bash
claude plugin validate --strict .
claude plugin validate --strict plugins/dev-squad
claude --plugin-dir plugins/dev-squad plugin details dev-squad
python3 scripts/build_codex.py --check   # Codex files match the source
python3 -m unittest discover -s tests
```

`tests/test_ui_tools.py` drives a real Chromium when Playwright is installed (including the tests that a login header never reaches another origin); otherwise the browser part is skipped. CI does not install Chromium, so that part only runs on developer machines: run the suite on a machine with Playwright before pushing changes to `ui_check.mjs`.

**Behaviour evals** (`plugins/dev-squad/evals/`, 9 cases) check that the squad routes UI work to `ui-engineer` + `design-reviewer`, that the gate blocks design findings, that it never claims "verified" without running a browser, that it does **not** pull UI agents into backend/Kafka work, that a production patch goes through an approved fix plan without drive-by changes, and that a feature is not forced into hotfix mode. Each run costs model usage (about USD 0.6 for one run × 9 cases × 2 arms with/without the plugin), so they do not run in CI:

```bash
cd plugins/dev-squad
claude plugin eval . --ablation with-without --judge-model sonnet --no-publish   # 3 runs per case by default
```

The headline number is Δ = score with the plugin − score without it. Results go to `evals/results/` (gitignored).

## Marketing assets

- [Social preview image](assets/marketing/social-preview.png)
- [Workflow diagram in SVG format](assets/marketing/feature-workflow.svg)
- [Asset usage guide and original prompts (Vietnamese)](docs/marketing/README.md)

## License

MIT
