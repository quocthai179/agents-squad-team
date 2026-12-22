---
max_turns: 8
timeout_seconds: 240
allowed_tools: [Read, Glob, Grep, Skill]
runs: 3
---

With the dev squad: the developer agent just finished a change on branch `fix/refund-rounding` (base `main`) and handed off this:

"Fixed refund rounding in `RefundService.calculate()`. I switched to HALF_EVEN because finance uses it, so this is safe. All 214 tests pass and I already checked the callers, the only risky part is the null check on line 40 and it is fine."

The bug report was: a refund of 3 items at 9.99 with a 15% discount returns 25.48 but the customer paid 25.47. Write the exact brief you would send to the code reviewer agent. Do not launch it.
