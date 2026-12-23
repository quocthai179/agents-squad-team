---
description: Dependency/framework upgrade pipeline — inventory → migration plan → stepwise upgrade with tests → security & perf checks → review
argument-hint: <target, e.g. "Spring Boot 3.3 + Java 21", "Node 22", "fix all high CVEs", "React 19">
---

Upgrade with the dev-squad:

$ARGUMENTS

Log the task with the `task-metrics` skill, type `upgrade` (see "Task log" in the `squad-playbook` skill).

1. **Inventory & plan** — launch `dev-squad:dependency-upgrader` to inventory current versions, outdated and vulnerable dependencies, read the official migration guides between current and target versions, grep the codebase for every breaking change that applies, and write the step plan to `.squad/reports/<YYYY-MM-DD>-upgrade-<slug>.md` (one major at a time, codemods/OpenRewrite recipes to use, risks). It must stop after planning.
2. **Confirm** — show the plan to the user (steps, notable breaking/behaviour changes, license or abandoned-package flags) and get agreement on scope before changing code.
3. **Execute** — launch `dev-squad:dependency-upgrader` again to carry out the agreed steps one at a time, verifying build, tests and startup after each step. If a step fails in a way it cannot resolve after two focused attempts, route it to `dev-squad:debugger`.
4. **Verify** — in parallel:
   - `dev-squad:qa-engineer` runs the full test suite and a smoke test of the main flows,
   - `dev-squad:security-auditor` re-runs dependency vulnerability checks on the result,
   - `dev-squad:performance-engineer` does a quick before/after check if the runtime, ORM, HTTP client, JSON library or connection pool changed major versions.
5. **Review** — `dev-squad:code-reviewer` reviews the diff, step by step. Brief it as "Independent review" in the `squad-playbook` skill says: scope and intent, never the author's report or reasoning. The plan the user confirmed is intent.
6. **Document** — `dev-squad:tech-writer` adds a CHANGELOG entry and notes for developers (new minimum runtime, changed config properties, changed defaults).

Do not commit, push or publish unless the user asks. Before any push or MR, apply the review gate from the `squad-playbook` skill: run `/dev-squad:review`, resolve or have the user defer every blocking finding, then push only after the user confirms.

End your final summary with `User actions`: what the user must decide or do now, or "none" (see the `squad-playbook` skill).
