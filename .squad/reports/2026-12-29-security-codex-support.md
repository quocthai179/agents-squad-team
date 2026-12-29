# Security audit: Codex support (origin/main..29aeda6)
Overall risk: Low (4 rounds, tested with Codex CLI 0.180.0 and a mock model server)

Resolved: `config_file` bypass (High), `\x` TOML escape bypass (High), `model_instructions_file` and `model_catalog_json` (Medium), sandbox/approval keys accepted (Medium), symlink walk, `.codex` symlink, look-alike role names, `tree_state.py` gaps and crashes (Low).

Open: G, Low (CWE-354), `tree_state.py:46`: changes inside an uninitialised or broken submodule directory are not detected.
Not verified: macOS, Windows, other Codex versions.
