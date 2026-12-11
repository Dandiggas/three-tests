# three-tests

A skill for coding agents (Claude Code and other agents that read `SKILL.md`). It makes an agent prove that a code change is correct, with one of three tests:

1. **Full user journey** (end-to-end test)
2. **Rule that must never break** (property-based test)
3. **Old against new** (differential test, also called parity test)

The skill picks the test from the job. Then it makes the agent prove the check itself: the inputs must reach the real logic, and a planted bug must turn the check red.

## Install

Copy this folder to `.claude/skills/three-tests/` in a repo, or to `~/.claude/skills/three-tests/`.

```
git clone https://github.com/Dandiggas/three-tests ~/.claude/skills/three-tests
```

## What is in it

| File | What it is |
|---|---|
| `SKILL.md` | The skill |
| `references/research.md` | The research behind each rule, with sources |
| `examples/python/` | A runnable old-against-new test with Hypothesis |
| `examples/rust/` | The same test in Rust with proptest |

## Run the examples

```
cd examples/python && uv run --with pytest --with hypothesis pytest -q -s test_parity.py
cd examples/rust && cargo test
```

## How it was tested

Two agents rewrote the same small pricing module. One had no skill. One had the skill.

| | No skill | With skill |
|---|---|---|
| Result it reported | 73,762 comparisons, all match | 9 checks passed |
| Inputs that reach real logic | 12% of the random amounts | 52% to 68% |
| Planted bug turns the check red | Not tried | Yes |
| Check kept beside the code | No | Yes |

Limits: one task, one model, Python only. The end-to-end part and the Rust path were not tested with an agent.

## Credit

The three tests come from Addy Osmani, [How the Claude Code team thinks about verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/) (16 Nov 2026).
