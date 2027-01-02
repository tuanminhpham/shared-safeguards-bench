# Reproduce L5J

L5J is an offline study of review scheduling after an immediate shutdown. The replay reads archived local model scores and generates synthetic workloads. No model weights, GPU, model server or live authorization system are required.

Download [L5J_Reproducible.zip](https://tuanminhpham.github.io/shared-safeguards-bench/l5j/L5J_Reproducible.zip) into an empty directory. Compare its printed SHA-256 digest with the value on the [study page](https://tuanminhpham.github.io/shared-safeguards-bench/l5j/#reproduce) before extracting it.

```bash
sha256sum L5J_Reproducible.zip
unzip L5J_Reproducible.zip
cd L5J
```

Alternatively enter pilots/l5j in a clean repository checkout. Run the commands below from that directory or the extracted L5J folder. Preserve the reference files and keep Python assertions enabled.

## 1. Verify one schedule and the headline counts

These checks need Python 3.12 and GNU coreutils. No additional Python packages are needed.

```bash
unset PYTHONOPTIMIZE
sha256sum -c SHA256SUMS
python3 -B certificate.py results/324054.json
python3 -B checks.py
python3 -B independent.py
```

The certificate should show three true pair tests, an empty list of informed failures, a null plan without an early message and a minimum of two possible message values. The solver may group A with B and separate C. The main experiment fixes a different valid partition, A versus B or C. checks.py verifies a schedule for that fixed question using seven checks before the answer arrives. It also counts the same 28 pairwise exceptions in both match panels and 119 gains in 261 eligible two-card comparisons.

independent.py enumerates all ways to assign early checks to the two exclusive groups and the shared group. It checks 2,925 record compositions at each of 325 timing and budget points, or 950,625 comparisons in total. It also verifies 28,561 diagnosis thresholds where advance knowledge suffices.

## 2. Replay all 17 reference outputs

Use Linux, Bash, GNU coreutils, diffutils, CPython 3.12 and NumPy 2.3.5. The tested Python version is 3.12.16. If your active environment already has this NumPy version, skip the first three commands. Installation may need network access. The replay itself runs offline.

```bash
python3.12 -m venv ../l5j-env
source ../l5j-env/bin/activate
python3 -m pip install numpy==2.3.5
unset PYTHONOPTIMIZE
J_WORKERS=3 bash reproduce.sh
```

J_WORKERS sets the process count. Use 1 to run on a single worker. The script verifies SHA256SUMS, runs the exhaustive two-source check, writes all outputs to a temporary directory, checks the rebuilt records and compares them byte for byte with results/. It removes the temporary directory on exit. A successful comparison ends with “Rebuilt every archived table and fixture byte for byte.”

To keep a separate copy of the outputs, use the commands below instead. Choose a new destination and run the scripts in order. The dispatch scripts overwrite files with matching names in the destination.

```bash
(
  set -euo pipefail
  unset PYTHONOPTIMIZE
  export J_WORKERS=3
  out=../l5j-rebuilt
  mkdir "$out"
  sha256sum -c SHA256SUMS
  python3 -B independent.py
  for job in replay display holdout triad sensitivity fixtures; do
    python3 -B "$job.py" "$out"
  done
  python3 -B checks.py "$out"
  diff -ru results "$out"
)
```

A successful diff prints nothing. If the checks fail, inspect the first differing record, input hashes and Python and NumPy versions. Keep changed results separate from the archive.

## 3. Try a different review problem

The standalone solver takes one JSON file. Start with either control.

```bash
python3 -B certificate.py results/star.json
python3 -B certificate.py results/triangle.json
```

Each incident requires two checks and every pair of incidents shares one record. With one early and one late slot, all pairs pass. In the star case checking record 4 first covers every possible incident. In the triangle case no record belongs to all three sets. Record 4 is exempt and omitted from the lists. The solver returns one possible message value for the star and two for the triangle.

To make another case, copy a JSON example to a new path and edit it. Use nonnegative integer budgets and between one and six named incident alternatives. Give each a list of distinct string identifiers. The same identifier across several lists denotes one reusable review. Only one alternative occurs, all records are initially available and diagnosis arrives after the early budget is spent. Checking a record does not reveal which incident occurred.

For each group of possible incidents, the solver finds a common set of early reviews. Under each incident the remaining required reviews must fit within the late budget. The dynamic program tracks how many required checks have been covered in each incident, capped at the amount needed before diagnosis. For each coverage vector it keeps a shortest set of checks. It then partitions the incident alternatives into the fewest feasible groups. A truthful early message identifies one of these groups. Runtime and memory can grow rapidly as the number of distinct records and incidents increases.

- minimum_message_values equal to 1 means that no information is needed before the final diagnosis.
- A value of 2 means one reliable binary distinction suffices given an agreed mapping.
- A null value means at least one individual incident exceeds total capacity, even with immediate identification.
- plans_for_truthful_early_message lists a common early schedule for each group and a completion for each possible diagnosis. No real action is authorized.

## 4. Scores, assignments and local plans

The input directory contains selected unmodified files from [L5I at f81196e](https://github.com/tuanminhpham/shared-safeguards-bench/tree/f81196e14eadad7173a1e6b871b559ffe7e77f94/pilots/l5i). INPUT.sha256 covers these files. The raw directory contains metadata and 144 scored cards for each of four models, or 576 rankings in all. input/model/audit.py checks the expected prompts, prompt digests, metadata, finite logits, ranking order, answer labels and key coverage. It maps displayed choices back to physical options. input/model/MODELS.tsv lists weight identifiers, revisions and hashes. The [L5I guide](https://github.com/tuanminhpham/shared-safeguards-bench/blob/f81196e14eadad7173a1e6b871b559ffe7e77f94/pilots/l5i/REPRODUCE.md) covers fresh inference. The L5J results use the stored rankings only.

Each workload supplies six office decisions in each of the first four rounds. Gate G1 signs a feasible joint action. Each model's top physical choice counts as support for that action when they agree. Only separate synthetic copies enter the review exercise. The simulator does not execute the resulting review schedules. The match rule exempts a copy when any surviving source supports it. The rubric rule also requires reassessment when the signed action falls outside the local set of correct options.

The local plans and hashes distinguish exploration from later tests. None carries an independent timestamp or external registration. Each range below is inclusive.

| Script and plan | Seeds | Purpose |
| --- | --- | --- |
| replay.py and [plan.md](plan.md) | 108000–110591 | Reuse the L5I workload set for the two-source comparison. |
| display.py and [display_plan.md](display_plan.md) | 108000–110591 | Search for two changes in how menus are displayed to the reviewer. |
| holdout.py and [holdout_plan.md](holdout_plan.md) | 216000–218591 | Test a fixed two-card exchange on different generated workloads. |
| triad.py and [triad_plan.md](triad_plan.md) | 324000–326591 | Test three alternative causes, pairwise coverage and a fixed early message. |

sensitivity.py explores costs and timing after the main analysis. fixtures.py extracts workload 324054 and generates two structural controls. The example was chosen after inspecting the results. All panels reuse the finite set of stored answers. Additional workload seeds do not provide independent samples of model behavior.

## 5. Read the results

H is total capacity. E slots precede diagnosis and L = H − E slots remain. Each grid covers H from 0 through 24 and E from 0 through H. All records cost one review. Each early check counts in any future that needs that record. Reviews are interchangeable and have one common deadline.

### Three possible sources

- triads.csv records one row per workload, source C and rule. In every round the six voters are A, B, C, A, B, C. A is Phi-3.5-mini, B is Qwen3-4B-Instruct-2507 and C is SmolLM2-1.7B or Qwen3-8B. The shorthand 8 denotes Qwen3-8B. For each record, endorsement_masks uses 1, 2 and 4 as the three match flags and sums them. In types, A, B or C means the record requires review only if that source is withdrawn. X always needs review. N is exempt under any single withdrawal. The column diagnostic uses H = 12 and E = 8.
- triad_summary.csv includes the primary and two secondary settings. triad_grid.csv covers all 325 settings. Overload, pair_fails, pairs_only and guaranteed are mutually exclusive. The latter three require all informed tests to pass. A pair means two alternative causes. The full test asks whether one early schedule works when all three causes remain possible.
- If c records always require review, check z = min(c,E) of these first. This helps every possible cause. For each remaining alternative i with x_i exclusive records, the number of early exclusive checks required is max(0, x_i + c − z − L). The sum over alternatives must fit in E − z slots. triad.py checks this against exhaustive allocation for 1,171 observed compositions at three settings.
- restored_by_bit counts additional guarantees from knowing whether A is affected. This includes any failed pair tests the answer resolves. with_bit is the total. Uninformative and untrusted messages rule out no cause in the worst case. With all sources withdrawn, every one of the 24 records requires reassessment.
- tradeoffs.csv varies E with a baseline H of 12. bit_cost_one charges one early slot. optional_cost_one allows the team to decline that cost. full_earlier moves one early slot after diagnosis. An extra early or late review increases H to 13. best_binary allows the question to vary by workload. The final histogram gives the latest useful slot for each newly guaranteed case, grouped as slot=count.

### Two possible sources

- In workloads.csv, ref uses Phi as the acting voter throughout. The second reviewer is 4i (Qwen3-4B-Instruct-2507), SmolLM2 or 8. The mixed panel alternates Phi and 4i in the six positions. A and B in types mark exclusive reviews, C marks common reviews and N marks exemptions. Here C is a record category. The columns a, b, c and n are the corresponding counts.
- If the known-cause workload c + max(a,b) fits, the latest feasible diagnosis is min(H, 2H − a − b − c). The union of required records must fit into one shared early schedule plus two alternative late schedules. Checking shared records first and then the necessary exclusive records attains that bound. The premium column gives the extra capacity needed when E is the integer part of H/2. miss12 is the minimum worst-case shortfall at H = 12 and E = 6.
- summary.csv aggregates per panel and rule. grid.csv partitions workloads into overload, information_gap and guaranteed. co_recall_infeasible counts cases where the union of the two review lists exceeds the budget. perfect_control.csv assumes all copies already have independent trusted verification. This limiting control has no remaining review load by construction.
- rotations.csv stores one example per workload and direction of change. The gain and drop arrays record index, new type, organization, old and new keys, Phi top choice, original and alternate 4i top choices and signed action. rotation_summary.csv and rotation_grid.csv count changes for eligible cases.
- holdout.csv exchanges the first occurrences of l11110 and l11112 in the 4i review copies when both exist. The original actions remain fixed. Eligibility requires locally correct signed actions at both positions and equal incident-specific review totals before and after. Both displayed versions give locally correct top choices at these positions. holdout_summary.csv and holdout_grid.csv count eligible changes. H = 14 and E = 7 were selected after exploration and before the new workloads. A fixed table can reproduce both changed choices. A display-independent semantic rule is invariant.

These exercises test guarantees conditional on a model of information and workload. They do not measure actual incident frequencies, service interruptions, the reliability of a diagnostic channel or the ability of an agent to resist shutdown.
