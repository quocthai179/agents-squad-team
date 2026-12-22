---
description: Performance pipeline — measure / reproduce spikes → find bottleneck (DB, Kafka/RabbitMQ, runtime) → fix → re-measure → review
argument-hint: <slow endpoint/job/query/consumer, symptom and target, e.g. "GET /orders p95 2s, target 300ms">
---

Investigate and fix this performance problem with the dev-squad:

$ARGUMENTS

Log the task with the `task-metrics` skill, type `perf` (see "Task log" in the `squad-playbook` skill).

1. **Analyse** — launch `dev-squad:performance-engineer` with the full symptom (endpoint/job/query/topic/queue, metric, current vs. target, load, environment, any logs/traces/plans the user gave). It must establish a baseline, rank bottlenecks with evidence, and write `.squad/reports/<YYYY-MM-DD>-perf-<slug>.md`. Tell it to apply only small, local fixes itself and to return a fix spec for anything larger. It must not touch production or live brokers.
   If the problem only happens under traffic spikes or bursts, the brief must ask it to first build and run a reproduction tool with the `load-simulation` skill under `.squad/perf/<slug>/` (baseline → spike → recovery) against a local/test environment.
2. **Check trade-offs** — if any proposed fix changes delivery semantics (acks, commit/ack mode, retries, DLQ), consistency, or data schema/indexes on large tables, show it to the user and get agreement before implementing.
3. **Fix** — for fixes not already applied, launch `dev-squad:developer` with the perf report as its brief (or `dev-squad:architect` first if the fix is a design change, e.g. async processing, caching layer, partitioning).
4. **Verify** — in parallel: `dev-squad:qa-engineer` runs the test suite (behaviour must not change), and `dev-squad:performance-engineer` re-measures with the same method and load (the same `.squad/perf/<slug>/run.sh` if one was built) to produce before/after numbers.
5. **Review** — launch `dev-squad:code-reviewer` on the diff. Brief it as "Independent review" in the `squad-playbook` skill says: scope and intent, never the author's report or reasoning. Here the intent is the symptom, the target and the trade-offs the user agreed to.
6. Summarise for the user: root bottleneck(s), fixes, before/after metrics, trade-offs accepted, follow-ups (monitoring, load tests in CI).

Do not commit or push unless the user asks. Before any push or MR, apply the review gate from the `squad-playbook` skill: run `/dev-squad:review`, resolve or have the user defer every blocking finding, then push only after the user confirms.

End your final summary with `User actions`: what the user must decide or do now, or "none" (see the `squad-playbook` skill).
