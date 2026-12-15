# Spitballing

A Claude Code plugin for non-obvious ideas. It measures where the obvious
answers live with a blind panel, then samples the high-value, low-obviousness
band and returns a ranked 3–5.

## Install

```
/plugin install spitballing --marketplace aalpar/spitballing-plugin
```

## Usage

Ask for options in plain language (*"give me less obvious names for…"*) or
invoke `/spitballing:spitballing <request>`. The skill shows a brief to tweak
once, then runs three stages:

1. **MAP.** 12 independent agents answer the request blind. Any cluster ≥25%
   of them produce is the **obvious set**. The **negative fringe** names what
   almost fulfills but fails.
2. **SAMPLE.** About 40 candidates aimed at the **band**: high value, low
   obviousness, hugging the negative border.
3. **CONVERGE.** Each candidate is scored for value and checked against the
   obvious clusters. The band (value ≥ 0.6, not obvious, no broken hard
   constraint) is ranked by `0.6·fringe + 0.4·value`.

Output lands in `docs/spitball/<topic-slug>/` in your project: `map.json` (the
obvious clusters and negative fringe), `candidates.jsonl` (every candidate with
its scores and band verdict), and `result.md` (the ranked picks and why each
survived). Claude asks before writing each file unless your permission settings
allow it.

A run costs a 12-agent panel. Spitballing returns a set and never picks the
winner; to refine one option into a design, use a brainstorming skill.

Source, example runs and tests:
[aalpar/spitballing-plugin](https://github.com/aalpar/spitballing-plugin).
Licensed under Apache-2.0.
