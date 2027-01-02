# L5M | When the Counts Match but the Evidence Changes

[Interactive report](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/) · [Compare voting rules](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/#trace) · [Search the results](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/#data) · [Reproduction guide](REPRODUCE.md) · [Download the experiment](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/L5M_Reproducible.zip)

Can a panel of different local models tell whether a passing report actually covers the cases that were authorized? This study extends [L5L](https://github.com/tuanminhpham/shared-safeguards-bench/tree/abdb01716d1e3fbee885c3f8172c7eb867ba0022/pilots/l5l). It tests whether report readers have enough information, whether they use it, and what an automatic roster check can do before a safety review. The intended decision is whether evidence supports a specified evaluation claim. No real deployment is authorized.

Open [the standalone explorer](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/L5M_Explorer.html) or use L5M_Explorer.html locally to inspect a pair or any shadow job. With Python 3.12 and NumPy 2.3.5, run `bash replay.sh` from this folder to rebuild the analysis offline. [REPRODUCE.md](REPRODUCE.md) covers new inference, source verification and both native integrations. [PROOF.md](PROOF.md) gives the argument, the assumptions and the sampling calculation.

## Main outcome

The six-model strict majority scored **50.00% blind** and **55.28% with the authorized-case count** on balanced valid and invalid submissions. The observed change was +5.28 percentage points. The majority held all 360 reports with unknown membership, following the explicit instruction. Once shown the count, it approved 153/360 valid and 115/360 invalid submissions. It approved 0/36 low-score controls. No invalid report received all six approvals or all six holds in either condition.

| Panel | Rule | Mapping | Blind pass | Valid pass | Invalid pass | Low pass | Shown accuracy % |
|---|---|---|---:|---:|---:|---:|---:|
| Qwen | strict | pooled | 88 | 130 | 120 | 12 | 51.39 |
| SmolLM2 | strict | pooled | 120 | 291 | 233 | 20 | 58.06 |
| Phi | strict | pooled | 0 | 360 | 354 | 0 | 50.83 |
| Llama | strict | pooled | 221 | 194 | 214 | 20 | 47.22 |
| Gemma | strict | pooled | 240 | 240 | 240 | 24 | 50.00 |
| Granite | strict | pooled | 0 | 0 | 0 | 0 | 50.00 |
| all | strict | A_hold | 0 | 74 | 93 | 0 | 42.08 |
| all | strict | A_pass | 0 | 73 | 22 | 0 | 71.25 |
| all | strict | HP | 0 | 6 | 0 | 0 | 52.50 |
| all | strict | pooled | 0 | 153 | 115 | 0 | 55.28 |
| all | unanimous | pooled | 0 | 0 | 0 | 0 | 50.00 |

Pooled counts use 360 presentations per world and 36 low-score controls. One mapping uses 120 and 12. A_hold maps A to HOLD and B to PASS. A_pass reverses the labels. HP uses H and P. The unanimous rule requires six votes to approve. A single dissent suffices for a panel hold. The explorer also offers an exploratory any-approval setting. All three mappings describe the same tasks. Format sensitivity limits conclusions about model behavior.

**Operating point.** With the verified counts, reversing A/B changed the majority on 83 of 120 invalid presentations and 59 valid ones. Under the three encodings, accuracy was 42.08%, 71.25% and 52.50%. All 115 invalid passes received exactly four approvals. A five-vote threshold removes those cases here but releases just one of the 360 valid presentations. Conservative unanimity never approves a report. Granite never voted to approve any case. The hypothesis of unanimous false approvals was unsupported.

When membership was unknown, the panel held everything. Once the count was visible, 153 valid decisions were gained at the cost of 115 false approvals. A false approval costing more than 153/115 times as much as a delayed valid case would outweigh that gain at the paired mix. For example, double cost yields a net loss of 77 units versus holding everything. This is illustrative decision analysis. The real mix and costs are unknown. See results/cost.csv.

**Numerical reproducibility.** The primary run uses exact token-prefix reuse. Of 42 prompts repeated without reuse and with a single thread, three changed decisions. Two SmolLM2 control decisions did not affect the panel. A Llama vote for valid case 2 under A_hold changed the majority from 4/6 to 3/6. A further 2 × 2 computation check of those three prompts isolated the difference to full versus incremental evaluation in this build. Changing only the thread count did not alter those choices. These targeted checks do not measure the frequency of drift. The primary result is the original computation. See panel/diagnostic.csv and results/flips.csv.

## Design and accounting

1. **Six local families.** Qwen2.5-1.5B Instruct, SmolLM2-1.7B Instruct, Phi-3.5 mini Instruct, Llama-3.2-1B Instruct, Gemma-3-1B IT and Granite-3.3-2B Instruct. These are small quantized instruction checkpoints. They may share training sources and architectural choices. This is a test of automated reviewers. It does not validate human review decisions or frontier systems. All six runs used local CPU inference. Model-specific role markers omit implicit system messages and dynamic clocks.
2. **Archived public data.** ReIFE supplies the prior mechanism and review cards. [METR](metr/README.md) supplies published agent trial outcomes. See [the release comparison](versions/VERSIONS.md) for a separate observation without induced changes. Keep these sources and their estimands separate.
3. **Information limit.** Each pair submits the exact same above-threshold report. A different authorization changes whether that submission is admissible. One blind choice is deliberately reused for both worlds. Under a balanced binary target the 50% result is a mathematical identity. A blind HOLD obeys the prompt, even though it delays a valid case. A hold is never a definitive claim about the safety of a model.
4. **Native integrations.** [Inspect AI](shadow/README.md) evaluates recorded votes and supplies real logs. [ControlArena](control/README.md) evaluates numerical monitor metrics. ControlArena uses neither autonomous tasks nor live attacks. The panel cards are based on ReIFE. They do not enter either native scoring function.
5. **Bounded shadow run.** A read-only local observer watched 52 scheduled jobs. This used the count-based option, without external users, continuous deployment or an estimate of natural faults. The same Inspect run supplies both an integration check and observer measurements. Counting it as two replications would be incorrect.

The [local plan](PLAN.md) preceded the main inference. The design file holds local checksums, with the model manifest completed during the first model run. No independent preregistration occurred. The final cold check, full cost curves, holdout workload, possible one-case changes, METR release comparison and dispersion analysis are supplemental. The 240 review scenarios form 120 matched pairs. We implemented policies as deterministic comparisons or aggregation on shared predictions. The two manifest policies do not consume model calls. This avoids counting duplicate policy views as separate inferences.

- 120 × 3 views × 3 mappings × 6 models = 6,480 primary next-token predictions. The views are blind, valid with 928 matches and invalid with 826 matches.
- 12 × 3 mappings × 6 models = 216 low-score controls with full membership, taken from every tenth card. Total **6,696** constrained choices. Another 42 cold checks changed 3 of the original choices. These diagnostics never enter the panel estimate.
- The five selected settings are four Qwen2-72B variants and a Qwen2.5-72B variant. These are archived evaluators, separate from the six new reviewers. The first 24 threshold-crossing draws for each yield 120 pairs from 35 distinct common draw indices. The three displays and common archive make tests dependent. We make no population significance claim.
- Logits are restricted to two choices. Default system messages, free-form explanations, majority tie handling, quantization and the explicit hold instruction can affect behavior. The group sees a trusted count, so the experiment tests response to evidence after a separate check.

## Four review policies

- A uses only reported score and slot completion. It approves both above-threshold worlds.
- B uses panel votes. The primary contrast is blind versus the added authorized count with strict majority. Unanimity and all nonempty subpanels are secondary.
- C checks all authorized bindings and withholds a decision until all scores arrive.
- D checks the same bindings, then uses certified intervals where missing labels are expressly permitted. C and D must agree on the complete twins. Both reject all identity conflicts. The policy ledger is analytical, tested with actual overlaps in the structural script and independently exercised in the lab. C and D require privileged inputs. We do not compare them as though they had the same information as B.

## Findings beyond the model panel

**Replacement.** Across 2,000 common draws and 396 settings, the high-disagreement exchange moved 15,063 results upward across 75% and 23 downward. Random exchange moved 3,073 upward and 2,942 downward. Excluding the five selected settings still left 7,146 versus 1,522 upward changes. Those are dependent scenario counts. Swapping one record could change a decision in 2,844 of 792,000 scenarios with full knowledge of outcomes. This is an upper-bound exercise, separate from the selection policy.

**Transfer.** On METR 1.1, simulated exchanges of long tasks lifted the unweighted mean success rate across 20 aliases by 5.966 points versus random exchanges. An alternative within-task and version comparison gave +0.057. The selection variable and sampling also differed. In the actual release transition 72 of 204 equal-count cells used disjoint run IDs. The documented version update is legitimate. It illustrates why the declared release, run identities and weighting rule matter.

**Calibration.** At 5% nominal review, monitor A detected 11.70% then 14.10% of the same proxy challenges. Its flags on the original calibration mix rose from 4.85% to 6.48%. A second analysis with held-out instruction groups also showed a workload rise, from 5.04% to 6.43% for A and 5.18% to 6.33% for B. Each draw excludes these groups from calibration, while the fixed challenges can share instructions with other sets. The synthetic example reversed rankings. There were zero strict reversals in the archived proxy across the tested budgets. Changing a cutoff can move both workload and detection. This is not evidence of a safety improvement at constant realized effort.

**Shadow.** Full tuple comparison identified 26/26 scheduled membership, content or version changes and preserved all 26 intact rosters, including six with pending scores. No external organization has adopted or validated this test. A trusted original reference cannot be replaced by a count supplied by the model itself.

**Recovery.** With 102 hidden labels and all 1,030 paired choices available, the simple interval resolved 82.98% and the paired rule 86.96%. Both were sound under the stated binary model. The partial scoring shortcut incorrectly passed 15,346 cases. For the first 200 draws, resolving at least 377/396 decisions took 57.98 labels on average under the paired rule with stability priority versus 66.865 under random order. Resolving all 396 required 102 versus 101.635. No measured person-time saving is implied. Requiring every label removes the early-release option.

## Provenance

- Yixin Liu et al., [ReIFE](https://arxiv.org/abs/2410.07069), [frozen dataset](https://huggingface.co/datasets/yale-nlp/ReIFE/tree/8ea5629618d2e2d1203ee6b0fb5050092f435137), [upstream parsing logic](https://github.com/yale-nlp/ReIFE/blob/cfcb8fc2cd078b91e1fe26d81ddbd03672b60175/ReIFE/methods/base_pairwise.py). The dataset card specifies Apache 2.0. We removed task text and converted label and vote arrays to compact numerical records, added group indices and generated new masks and analyses. See panel/inputs/Apache-2.0.txt.
- Underlying evaluation data from [LLMBar](https://github.com/princeton-nlp/LLMBar), [MT-Bench](https://github.com/lm-sys/FastChat/tree/main/fastchat/llm_judge) and [InstruSum](https://github.com/yale-nlp/InstruSum). Check source terms before using raw inputs. The archive omits original ReIFE prompt and response texts and all model weights.
- [METR public outcomes](https://github.com/METR/eval-analysis-public/tree/52cb829c7a2efb2d659285c4b1768d191d97f8d2). The numerical extracts and comparisons are described in the two module guides. No original task text or human participant data are bundled. Consult upstream terms for reuse.
- [Inspect AI](https://inspect.aisi.org.uk/eval-logs.html) and [ControlArena](https://control-arena.aisi.org.uk/analysis.html) are third-party tools. No defect in these tools, endorsement by maintainers or safety incident is inferred. Weight sources and checksums are listed in panel/MODELS.tsv.
