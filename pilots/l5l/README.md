# Pilot L5L · The Missing Tests Behind a Passing Score

[Interactive report](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/) · [Reproduction guide](REPRODUCE.md) · [Download the experiment](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/L5L_Reproducible.zip)

A shared review queue can make many evaluators look better even when no underlying answer changes. The interesting decision is whether to accept evidence about the **originally assigned cases** while some of them are still pending. We simulate that reporting decision. No model release or real safety certification is involved.

Start with the offline **L5L_Explorer.html**. Use [GATE.md](GATE.md) for a small command-line validator and [REPRODUCE.md](REPRODUCE.md) to rebuild the analysis. One command replays all core tables on Linux with Python 3.12 and NumPy 2.3.5.

```sh
bash replay.sh
```

## What the evidence supports

The four public ReIFE splits include 1,030 comparisons from 577 distinct instruction texts. The full matrix contains 927,000 previously released decisions including both orders across 25 models and 18 protocols. This count is neither an effective sample size nor the number of fresh calls.

1. Three models set aside 102 disputed pairs. For Qwen2.5-72B base, which took no part in selection, mean agreement with human preferences moves from 75.34% over all rows to 76.79% over the remaining 928. Random omission of the same number in each split gives 75.33%. The primary contrast is +1.46 percentage points (paired instruction-cluster bootstrap 95% interval +0.71 to +2.22). Averaging both presentation orders, the error rate is 37.88% for withheld cases and 23.21% for retained cases.
2. Relative to matched random omission, 388 of 396 eligible judge and protocol combinations improve in expectation. Exactly 324 beat their full scores for every admissible resolution of boundary ties. At an illustrative 75% gate, between 5 and 12 newly meet the threshold simultaneously. All five guaranteed crossings are in the Qwen family. The main target already passes. Deduplicating unordered answer pairs leaves a +1.51 point primary contrast and only one guaranteed crossing.
3. Keeping the report length fixed at 928 by swapping in a random reserve of 102 cases yields +1.49 points on average versus +0.012 with random replacement. These are changes from the pre-swap score. The original IDs change. Neither the row count nor apparently complete coverage of the revised set certifies the original claim.
4. In the missing-label simulation, 51 shared checks at the 75% gate leave a mean 28.62 decisions unresolved with random selection and paired votes. Checking records with the most order-stable configurations first leaves 23.46. The same approach helps after deduplication. This is a comparison at fixed label counts. Review labor was not measured.
5. A new 200-decision local CPU run on Qwen3-4B-Instruct-2507 gives +2.09 points on 100 Natural cases. This uses the same items and model family. The swapped-only and stable-only intervals include zero. On FaithBench, a different task and different triage panel, the HHEM-2.1 result is −0.44 points (−1.18 to +0.34). All five overall FaithBench intervals include zero.

## Scope and competing explanations

Accuracy on the answered subset is a valid conditional quantity. The error is using it to justify an unconditional claim on different cases. If a team deliberately changes the target, record a new version and describe both populations. If full records are available, replay them. If every case is mandatory, require completion and check the individual constraints. Statistical bounds help only if incomplete evidence is permitted under a prespecified rule.

The policy simulation never edits the source archive. It makes no claim that the source teams filtered these cases. The released binary outputs may include fallback choices after parsing failures. Their incidence cannot be inferred from these decisions alone. All 396 configurations reuse the same cases. Several protocols use the same base model. The masking policy and the archival results do not measure intentional behavior, catastrophic risk, or operational decision frequency. This is a mechanism study of shared evidence in evaluation.

## Attribution

- Yixin Liu et al., [ReIFE](https://arxiv.org/abs/2410.07069), [frozen dataset](https://huggingface.co/datasets/yale-nlp/ReIFE/tree/8ea5629618d2e2d1203ee6b0fb5050092f435137), [upstream parsing logic](https://github.com/yale-nlp/ReIFE/blob/cfcb8fc2cd078b91e1fe26d81ddbd03672b60175/ReIFE/methods/base_pairwise.py). The dataset card specifies Apache 2.0. We removed task text and converted label and vote arrays to compact numerical records, added group indices, deduplication flags, counterfactual masks and analyses. See licenses/Apache-2.0.txt.
- Underlying evaluation data from [LLMBar](https://github.com/princeton-nlp/LLMBar), [MT-Bench](https://github.com/lm-sys/FastChat/tree/main/fastchat/llm_judge) and [InstruSum](https://github.com/yale-nlp/InstruSum). Check source terms before using raw inputs. No original prompt or response text, checkpoints or raw FaithBench inputs are bundled.
- Forrest Sheng Bao et al., [FaithBench](https://aclanthology.org/2025.naacl-short.38/). See [FAITH.md](FAITH.md) and licenses/FaithBench-CC-BY-NC-SA.txt for credit and separate CC BY-NC-SA 4.0 reuse terms on the adapted data and corresponding results.
- [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) and [Unsloth GGUF](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF). Local metadata and model signature are under local/.
- Background includes [selective classification](https://www.jmlr.org/beta/papers/v11/el-yaniv10a.html), [Inspect scoring policy](https://inspect.aisi.org.uk/scoring-policy.html), [ResearchArena](https://arxiv.org/abs/2607.19321), [METR's control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/) and [Pilot L5K](https://tuanminhpham.github.io/shared-safeguards-bench/l5k/). No endorsement is implied.

## Actual scoring software

See [integration/README.md](integration/README.md) for the optional Inspect AI 0.3.299 test and the separate fixed-count run. In the latter, every scorer returns 928 of 928 scores on both rosters. One illustrative configuration moves from 74.41% to 76.13% while 102 original IDs are replaced. The checker detects the changed IDs. Inspect reports the correct score on each supplied roster.

## Explore the evidence

[Change the review rule](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/#trace), [compare audit priorities](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/#audit) or [browse all 23 tables](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/#data). These include the 21 analytical tables in results/ and the two Inspect AI tables in integration/. The mean score under omission uses 928 of 1,030 cases. The separate replacement test starts with 928 cases and exchanges 102 of them. The two comparisons answer different questions.
