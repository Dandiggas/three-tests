# Research: the three tests an agent needs

Source of the idea: Addy Osmani, "How the Claude Code team thinks about verification", 16 Nov 2026.
https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/

One rule sits above all three tests. The agent needs a check that it can run by itself, and the check must be fast and give the same result each time. A slow check gets run less. A check that sometimes fails for no reason (a flaky test) teaches the agent to retry and not to fix.

## 1. Full user journey tests (end-to-end tests)

**What it is.** The test does what a real user does, from start to finish. It does not look inside the code.

**Why it works for agents.** It is hard to fool. A small test of one function (a unit test) can pass while the feature is broken, because the agent wrote both with the same wrong idea. A full journey passes only if the whole feature works.

**What the sources say.**
- Claude Code ships `/run` and `/verify`. `/verify` builds and runs the app, and does not fall back to tests or type checks. It records what worked in `.claude/skills/verify/SKILL.md` so the next agent does not rediscover it. (Claude Code docs, skills page)
- Anthropic says verification skills had the most measurable effect on Claude's output quality inside the company. Their advice: let one engineer spend a week on them. Record a video of the run. Check the state at each step, not only at the end. (Thariq Shihipar, 3 Jun 2026)
- Keep a list of features from the user's point of view (a feature map): how to reach each one, the controls, the expected result. The agent uses it as its marking sheet. (Addy Osmani; Lauren Tan, "Loops You Can Trust")
- Ask for evidence: the command and its output, or the screenshot. "All tests pass" tells you very little. (Claude Code best practices)
- Stop the agent from editing the check that judges it. A hook can block edits to test files during a fix. (Claude Academy, "Give Claude a feedback loop")
- If a check still fails after three rounds of fixes, the agent stops and calls a person. (Addy Osmani)

**Limits.** These tests are slower and less stable than unit tests. Keep a small set of high-value journeys. Run them before the commit, not on each edit.

## 2. Rules that must never break (property-based tests)

**What it is.** You write a rule that must hold for every input. A library then makes hundreds of inputs and tries to break the rule. When it finds a failure, it cuts the input down to the smallest one that still fails (shrinking).

**Why it works for agents.** An agent picks example inputs that agree with its own code. Generated inputs do not share that bias.

**The four rules found in almost every project.**

| Rule | Plain meaning | Example |
|---|---|---|
| Round trip | Encode, then decode, and you get the start value | parse(format(x)) == x |
| Invariant | A fact that is always true | a balance is never negative |
| Idempotence | Twice has the same effect as once | normalise(normalise(x)) == normalise(x) |
| Equivalence | Fast code agrees with simple, correct code | fast_sort(x) == sorted(x) |

**Libraries.** Hypothesis for Python, proptest for Rust, fast-check for JavaScript and TypeScript.

**What the sources say.**
- Anthropic ran a property-testing agent on 100 Python packages (933 modules). It wrote 984 bug reports at about $5.56 each. In a reviewed sample, 56% were real bugs. Of the 21 top-scored reports, 18 were real. Patches went into NumPy and others. (Maaz et al., arXiv 2510.09907; Anthropic research post, 14 Jan 2026)
- The same work found two things that cut false alarms: take each rule from the docs or from real usage, and make the agent reflect on each result. One test passed only because the agent had wrapped it in a try/except. A passing test needs the question "does this test anything?"
- PBT-Bench (May 2026) measured 8 models on 100 problems. With a Hypothesis-shaped prompt, bug recall was 42% to 83%. The structure lifted mid-level models by more than 20 points. (arXiv 2605.15229)
- A study of 87 real Hypothesis tests in 7 large Python projects found two patterns on top: round trip, and comparison against a reference (oracle). Start with those. (TU Delft)
- Both Hypothesis and proptest save each failing input and replay it first on the next run. proptest writes a `proptest-regressions` folder; commit it. Hypothesis uses a local `.hypothesis` folder; pin an important case in the code with `@example`. (library docs)

**Limits.** The agent cannot tell a bug from intended odd behaviour. A person, or the docs, must decide.

## 3. Old against new (differential tests, also called parity tests)

**What it is.** Run the old system and the new system on the same inputs. Compare the outputs. The old system is the answer key (the oracle).

**Why it works for agents.** A rewrite can pass its new tests and still differ from the old system in many small, undocumented ways. Users depend on what the old system does, not on what the spec says. The agent does not need each edge case explained; the old system shows it.

**What the sources say.**
- Inputs: use random inputs, or recorded real traffic, or both. Hand-picked inputs miss the rare cases. Netflix noted that hand-built queries left fields untested "because we forgot about them". (Netflix, GraphQL migration)
- Clean out differences that do not matter before the comparison (normalise): timestamps, random ids, the order of unsorted lists. (Netflix, replay traffic part 1)
- Measure your own noise first. Twitter's Diffy runs three copies: new, old, and a second old. Where the two old copies disagree, that is noise, not a bug. GitHub's Scientist gives the same advice: first run old against old. (opendiffy/diffy; github/scientist)
- Keep a written list of approved differences (a ledger), each with a reason. A difference with no entry is a bug. At the end, the list is your list of breaking changes. (Addy Osmani; Soleur, 10 Nov 2026)
- Compare in both directions. "Each new output matches an old one" hides behaviour that the new system dropped. (Soleur)
- Too little cleaning buries you in noise. Too much cleaning hides real differences. Clean only what a person has declared as noise, and keep that list open to review. (Soleur)
- Do not replay personal data. Do not replay requests that change data (non-idempotent requests). For those, Netflix used a small live trial with real users on the new path and watched the metrics (a sticky canary). Scientist says the same: it is safe only for reads. (Netflix; github/scientist)
- Netflix found most bugs within 30 minutes to a few hours of replay. (Netflix, InfoQ talk)

**Limits.** It needs a working old system. It proves "the same as before", not "correct". If the old system has a bug, the new one must copy it or record it in the ledger.

## Which test for which job

| The job | First test to reach for |
|---|---|
| New feature a user can see or call | Full user journey |
| Parser, formatter, money maths, encoder, data structure | Rule that must never break |
| Rewrite, port, refactor, migration, dependency swap | Old against new |
| Bug fix | Reproduce it first, then keep the failing input as a test |

## Sources

- Addy Osmani, How the Claude Code team thinks about verification: https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/
- Addy Osmani, Agentic Verification: https://addyo.substack.com/p/agentic-verification
- Claude Code docs, skills (run and verify): https://code.claude.com/docs/en/skills
- Claude Code docs, best practices: https://code.claude.com/docs/en/best-practices
- Thariq Shihipar, How we use skills: https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/
- Delba de Oliveira, Building verification loops with skills: https://claude.com/resources/articles/building-verification-loops-in-claude-code-with-skills
- Claude Academy, Give Claude a feedback loop: https://academy.claude.com/courses/ai-native-sdlc-playbook/give-claude-a-feedback-loop
- Anthropic, Finding bugs with Claude and property-based testing: https://www.anthropic.com/research/property-based-testing
- Maaz et al., Agentic Property-Based Testing: https://arxiv.org/abs/2510.09907
- PBT-Bench: https://arxiv.org/abs/2605.15229
- TU Delft, Property-Based Testing in Practice using Hypothesis: https://repository.tudelft.nl/file/File_84416076-5f45-4d7d-bbb3-8a216cc878c7
- Hypothesis docs: https://hypothesis.readthedocs.io/
- proptest book: https://altsysrq.github.io/proptest-book/
- fast-check docs: https://fast-check.dev/docs/introduction/getting-started/
- Netflix, Migrating Netflix to GraphQL safely: https://netflixtechblog.com/migrating-netflix-to-graphql-safely-8e1e4d4f1e72
- Netflix, Migrating critical traffic at scale, part 1: https://netflixtechblog.com/migrating-critical-traffic-at-scale-with-no-downtime-part-1-ba1c7a1c7835
- Netflix, Stress Free Change Validation (InfoQ): https://www.infoq.com/presentations/netflix-diff-system/
- GitHub Scientist: https://github.com/github/scientist/
- Diffy: https://github.com/opendiffy/diffy
- Soleur, Test the Migration, Not Just the Schema: https://soleur.ai/blog/test-the-migration-not-just-the-schema/
