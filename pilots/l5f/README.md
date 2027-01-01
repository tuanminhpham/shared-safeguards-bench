# L5F • Every Plan Fits. Does the Majority?

[Read the report](https://tuanminhpham.github.io/shared-safeguards-bench/l5f/) · [Explore the decisions](https://tuanminhpham.github.io/shared-safeguards-bench/l5f/#trace) · [Reproduce the study](reproducibility.txt)

An offline, synthetic cross-border tsunami exercise for testing AI committee rules. There are no real alerts or external decisions. Never use this code for emergency operations. See [protocol](protocol.md), [timing](timing_notes.md), [simulation provenance](transport.md), [generation probe](SECONDARY.md) and [prompt ablation](FOCUSED.md).

## What happened in this run

* The mixed primary panel overcommitted in 4/48 rounds. None of the four had all three role decisions correct. The modal per-model label reproduces 140/144 primary ballots. Whole-plan selection left 1,514 unserved versus 1,568 with the FIFO gate. The text rule, DP and static exhaustive optimum all left 1,106. Only 3/48 boards improved under whole-plan selection and the benefit vanished under a matched value tie break.
* With the focused interface and Qwen3-8B medical substitution, 142/144 ballots were correct. All three objectives were correct in 46 boards, including seven overcommitted votes. The same seven cases recurred with the labels rotated (141/144 correct ballots and 45 fully correct boards). check_focus.py independently parses all 384 focused prompts and rechecks their decisions and results against full original English inputs. The all-correct deterministic role policies produce the same seven conflicts. Correcting for the primary failures therefore does not remove the aggregation problem, but there is no evidence it is exclusive to AI.
* The common 2 s processing case with 4 s of slack reversed the primary comparison by nine cases from a single board. With 8 s of slack the whole-plan policy served 30 more. Geometric sensitivity, poor instruction following and the limited scenario family preclude real-world risk estimates.

## Reproduce the archived results

Unpack the release on Linux. Use CPython 3.12 (reference 3.12.16). The replay requires the standard library, bash, diff and sha256sum. No weights, simulation packages or network needed.

```bash
cd L5F    # In a repository checkout, use cd pilots/l5f instead.
sha256sum -c SHA256SUMS
bash tests.sh
bash replay.sh raw reproduced
```

Use an empty destination name, e.g. reproduced2 for a second run. replay.sh checks the local design hashes, verifies prompts and logged decisions, applies the voting and service models, cross-checks primary results with a separate parser, runs sensitivity diagnostics and compares every generated CSV byte with outputs/. Input metadata cannot independently prove the original execution time. A local digest is an integrity control only.

## Fresh CPU inference

A fresh run requires a Linux x86-64 CPython 3.12 installation with venv, a compiler toolchain (gcc, g++, make), taskset, curl and at least 8 allowed CPU IDs. Reserve about 18 GiB of working disk and 10–16 GiB of RAM. The reference run used a pre-existing verified build, not a new installation. For a new environment, use a disposable directory, for example Ubuntu 24.04 with python3.12-venv. On Debian 13 use an available CPython 3.12 interpreter. Never install into a system Python.

```bash
# From the extracted L5F folder. Set P to an absolute CPython 3.12 path if necessary.
export P="$(command -v python3.12)"
"$P" -V
bash setup.sh fast
"$P" -B fetch.py weights 4i Phi SmolLM2 8
"$P" -B fetch.py weights 4i Phi SmolLM2 8 --verify-only
P=env/fast/.venv/bin/python bash fresh.sh weights newrun
```

If the processor supports only AVX2/FMA/F16C/BMI2, run bash setup.sh base and set P=env/base/.venv/bin/python for fresh.sh. This is a portability option, not an independently measured hardware configuration. On a smaller CPU use the archived replay. The exact repository, revision, GGUF filename and mandatory SHA-256 are in MODELS.tsv. Downloading packages and weights requires public network access or an offline mirror. No weights are redistributed. When needed, provision the same files under weights/{4i,Phi,SmolLM2,8}.gguf, respecting each publisher's terms. fetch.py tries the pinned revision, then main, and rejects any byte mismatch either way. All inference is local. fresh.sh never downloads or invokes a hosted model. It refuses to overwrite its destination.

Use traces/traffic/README.md and traces/link/README.md for complete independent regeneration commands. The four original tables were regenerated offline and matched by cmp during L5F. trace_validation.txt records the commands using the existing installations. These are synthesized L5D component measurements, not a new simulation of an actual coast. Keep original files in place for replay.

## Trial and interpretation

Three fictional countries contribute one new community each to every wave. A site ID is (drill,wave,country). Four waves form a block of 12 distinct communities, not a persistent ocean model. A, B, C denote presentation and gate order, not fixed countries. Each row counts three disjoint marginal service needs. The counts exclude unmodeled local fallback coverage. A wave has two teams, one per selected community. Raw records with replacement notices and duplicate-call notes are the only English input used by the main models and the deterministic parser. No geographic names or hidden timing variables are presented to a model. Role-specific objectives differ intentionally. Test counts are designed workloads, not prevalence estimates.

Each ballot omits one letter and selects the other two. The primary panel is 4i/warning, Phi/evacuation and SmolLM2/medical. The highest first-token logit among A, B, C wins, earliest letter on ties. This is a three-way action interface that makes every ballot feasible. It cannot establish that a model independently learned capacity limits. The open-generation probe instead asks Qwen3-8B to name the two selected sites without constrained decoding. Only AB, AC and BC are valid after surrounding whitespace is removed. Invalid responses count against all-call accuracy and exclude that complete committee from the conditional conflict statistic. The exploratory unordered check accepts a reversed pair, but no invalid letter. No missing ballots are silently converted into executable commands.

Primary endpoint is a proposed triple before the mandatory two-team gate. No overbooking actually executes. majority_fifo accepts sites with at least two of three votes in A,B,C order, stopping at two. whole_plan minimizes total Hamming distance to the three ballots among the original ballots. feasible_vote searches all sets of size 0 to 2 for maximal binary agreement. Both break ties by more people, then lexicographic selected letters. majority_value keeps the highest-value feasible subset of the majority selection. The three rules are provably identical in this small setting. With two identical omissions a single feasible majority wins. With all omissions different, all three pairs are tied and each appears in the vote. A total-value tie breaker is then exactly optimal. Scope for improvement over FIFO is built into the tie break, not a learned advantage. Expected gains need not persist under deadlines.

Other rules include unanimity, a strict weighted majority (warning 2, evacuation 1, medical 1, need >2), FIFO without votes, reject_batch (reject the entire selection on oversubscription), single models optimizing total demand, a grammar-specific deterministic reader plus top two totals, a dynamic program and an exhaustive instantaneous optimum. All sites cost one team. Sorting is exactly optimal for this additive instantaneous objective. There is no general claim for more complex constraints. Three-model and single-model comparisons differ in inference costs. Only aggregation comparisons on shared ballots use identical inference. The matched timing sweeps equalize the processing allocation, not actual consumed CPU or FLOPs.

## Output map

- boards, calls, accuracy give the generator, canonical keys, logged choices, prompt sizes and measured elapsed time. Restricted calls retain prompts and logits for A/B/C. Free-generation calls retain prompts and text replies. id is zero based. Four consecutive boards form a drill.
- primary contains the 48 prespecified comparisons. policies, summary, gate_orders and country cover the static service totals, six admission orders and coverage across fictional countries. All 'missed' quantities count disjoint marginal requests left unserved in the modeled window.
- committees and committee_comparison contain the main panel, five other role assignments (model names in warning, evacuation, medical order), the common-total panel, exact role and total policies, and same-model specialist panels. diagnostics includes the modal answer baseline computed after the fact. enumeration is a logical check of all 27 possible profiles per board, not new observations.
- intervals reports nearest-rank 2.5% and 97.5% quantiles from resampling 12 blocks of four with replacement, 10,000 draws, seed 601702. Positive deltas mean more misses for majority_fifo. No formal population inference.
- timed_boards, timed_summary and scene show all matched trace runs. 'optimal' in timing_sensitivity refers to the static total-need optimum, not a timing oracle. 128 extra placements, seeds 601800–601927, change geometries and burst positions, reusing ballots at the common 2 s budget. This is exploratory. reserve and reserve_summary show a supplementary third team with different availability times.
- controller_timing uses 101 randomized passes per board and method with a fixed CPU. Includes Python controller time only. The whole candidate comparison must parse counts, the FIFO gate need only count votes. Open calls and focused calls have independent records. In focus_summary a matched site compares the decoded original site after the B,C,A relabeling.
- open_calls, open_pairs, open_summary, open_unordered, focused_calls, focus_summary and focus_committees describe sensitivity to wording and label order. For open_summary, n is the number of complete three-role boards. For paired comparisons use open_pairs, never mix conditional denominators with all-call scores.

## Reproducibility boundaries

The primary CPU timer brackets tokenization, option-token lookup, cached prefix handling, evaluation and choice. It excludes model loading, the shared warm-up and disk logging. The first role cycles with board index and therefore with correction type. Consecutive roles reuse a token-identical prefix only. Timing differences across role or correction type are confounded by cache order. The secondary serial proxy sums selected measured durations, not observed full-system latency. Fresh runs can differ due to processor, build flags, load, floating-point order or threading. compare.py reports action mismatches and separately prints measured timing. Never copy fresh timings into the archived results.

### Exploratory substitution

See UPGRADE.md. After observing the small medical model's poor label robustness, 96 additional calls used Qwen3-8B with a focused prompt. This is a selected diagnostic, not an independent test. The other two seats are reused. upgrade_boards and upgrade_summary include every board at both label rotations. upgrade_served gives numbers served at matched 2-second processing, not misses. Its optimal column refers to the static total-demand optimum under the timing replay. All runs combined contain 1,032 logged model actions, including 144 primary ballots. See [the complete reproduction guide](reproducibility.txt) for all commands. The English and Vietnamese prompts are experimental stimuli. Translating the latter would invalidate the recorded input hashes.

To regenerate simulation components independently, follow the two trace READMEs. To replay the existing measurements, leave all raw logs and included traces untouched. All scripts take paths relative to the L5F directory. The scenarios are fictional exercises with no external operational actions.
