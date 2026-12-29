# Merged review: Codex support
Date: 2026-12-29. Range: origin/main..29aeda6. Reviewers: code-reviewer (APPROVE), security-auditor (Low). No UI files in the diff.

Blocking: 0. Medium: 0. Low: 1 (tree_state.py does not see changes inside an uninitialised or broken submodule). Nits: 1 (hook text says /dev-squad:adopt).

Reported by the author, not reviewed: no workflow has been run with a real GPT model; tested only with Codex CLI 0.180.0 on Linux; squad-audit does not read Codex history; ChatGPT web not tested.

Decision: READY TO PUSH, waiting for the user's confirmation.
