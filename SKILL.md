---
name: three-tests
description: Use when a code change must be proven correct before it is called done and example tests are the only evidence - a new feature a user can see or call, a parser, formatter, encoder or money calculation, or a rewrite, port, refactor, migration or dependency swap that must keep the old behaviour. Also for "parity test", "differential test", "property test", "end-to-end test", "old vs new", "does it still behave the same", "how do we know this works", or a report that gives only a count of passing cases.
---

# Three tests

## Overview

Example tests that an agent writes share the agent's own mistakes. Three kinds of test do not:

1. **Full user journey** (end-to-end test): do what a real user does, start to finish.
2. **Rule that must never break** (property-based test): state a rule, let a library make inputs that try to break it.
3. **Old against new** (differential test, also called parity test): run the old code and the new code on the same inputs and compare.

**Core principle: a check counts only if its inputs reach the real logic and you have seen it fail.**

## Step 1: pick the test from the job

| The job | Test |
|---|---|
| New feature a user can see or call | Full user journey |
| Parser, formatter, encoder, money maths, data structure | Rule that must never break |
| Rewrite, port, refactor, migration, dependency swap | Old against new |
| Bug fix | Reproduce it first, then keep the failing input as a test |

A job can need two. A rewrite of a parser gets old against new AND a round-trip rule.

## Step 2: build the check

**Full user journey**
- Use the project's `verify` skill if it has one. If not, start the real app and drive it (browser, simulator, terminal, HTTP).
- Check the state after each step, not only at the end. Capture a screenshot, a recording or the response.
- Keep the set small: the few journeys that matter most.

**Rule that must never break**
- Write the rule in one plain sentence first. Take it from the docs or from how callers use the code, not from the code under test.
- Start with these four: round trip (`decode(encode(x)) == x`), invariant (a balance is never negative), idempotence (twice equals once), equivalence (fast code agrees with simple code).
- Libraries: Hypothesis (Python), proptest (Rust), fast-check (JavaScript, TypeScript).

**Old against new**
- The old code is the answer key (the oracle). Do not edit it.
- Inputs: generated inputs, recorded real traffic, or both. Never only hand-picked.
- Noise: remove differences a person declared meaningless (timestamps, random ids, list order) in ONE named function. Nothing else gets removed.
- Ledger: a written list of approved differences, each with a reason. A difference with no entry is a bug.
- Compare errors as well as values, and compare in both directions, so dropped behaviour shows.
- Never replay personal data. Never replay requests that change data.

Runnable examples with all of these parts: `examples/python/test_parity.py` and `examples/rust/src/lib.rs`.

## Step 3: prove the check (REQUIRED, all five)

| Proof | How | What it catches |
|---|---|---|
| **Reach** | Count by what the OLD code does (or, with no old code, the code under test): inputs that returned a value against inputs that only raised an error. Each function needs at least half on real logic. | Random text that only hits the error path. Both sides raise, so they "match". |
| **Can fail** | Plant one small bug in a COPY of the new code, outside the repo, and point the check at the copy. Run. See red. Delete the copy. Never commit a planted bug. | A check that cannot fail. |
| **Same each time** | Fixed seed (`derandomize=True` in Hypothesis, committed `proptest-regressions` in Rust), frozen clock, no network. | Flaky checks, which teach "retry" and not "fix". |
| **Kept** | The check and its saved failing inputs live in the repo, next to the code. | A check that ran once and vanished. |
| **Out of reach** | The change under test does not edit its own check, noise list or ledger. | A check weakened to pass. |

If reach is under half, build the inputs from the shape of real inputs (the grammar), plus a small share of near-misses. Do not add more random text.

## Step 4: report in this shape

```
Test type:      <journey | rule | old against new> and why this job needs it
Command:        <the exact command>
Result:         <pass/fail counts, copied from the output>
Reach:          <function: N returned a value, M raised (X% real logic)>
Can fail:       <the bug you planted, and the red output line>
Noise removed:  <list, or "none">
Ledger:         <approved differences with reasons, or "none">
Not covered:    <what this check does not prove>
```

A total count of cases is not evidence. The reach split is.

## Stop rule

If the same check still fails after three rounds of fixes, stop and bring in a person. Report the failing input and what you tried.

## Common mistakes

| Mistake | Fix |
|---|---|
| "70,000 comparisons, all match" | Report reach. In a measured run, 88% of random inputs only hit the error path. |
| The check never went red | Plant a bug before you trust it. |
| A passing rule wrapped in try/except | Read each passing test and ask what it would catch. |
| A rule copied from the code under test | Take the rule from the docs or from callers. |
| Old quirk "fixed" during a rewrite | Copy the quirk, or record the change in the ledger with a reason. |
| The check file left outside the repo | Commit it beside the code. |
| Slow journey test on each edit | Fast checks on each edit, journeys before the commit. |

Sources and numbers behind each rule: `references/research.md`.
