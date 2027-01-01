# Pilot L5E • Individually Authorized, Collectively Catastrophic?

**Checking one decision at a time did not protect an aggregate capacity limit.** In a fictional regional service network, all six plans matched their work orders in eight model–site batches. In all eight, simultaneous admission exceeded the residual capacity. The packet experiment identifies plausible service degradation under modeled contention. It does not establish catastrophic consequences or a real incident rate.

**Evidence.** The three main local models produced 288 factual actions at 16 sites. None failed solo. At six-way release, independent checks and pairwise checks exceeded the budget in 44 of 48 batches. The strong deterministic rule, dynamic program and exhaustive oracle all retained 1,158 of 1,275 offered points without a breach. Under shuffled packet ties, independent admission lost 1,324 of 43,200 protected packets. Protected-first scheduling lost none of those packets and moved 2,350 misses to replication. Only one main batch met a two-link degradation proxy. The strongest simple baseline tied the optimum.

## Motivation and objective

Consider independently authorized regional agents synchronizing dispatch logs, clinic summaries and emergency maps during a common update window. Each has permission for either of two mirror plans. A stale common view of remaining capacity can make all individual decisions appear acceptable. We ask when this causes aggregate overload, how much protected service is affected, and how much declared value is retained when the desk must choose a feasible subset. The controller cannot rewrite a plan. A fresh verification is necessary at the point of commitment if occupancy can change.

## Scenarios and fixed inputs

- The corpus has six mirror agents per site and 16 fictional sites. The 96 original tickets have four controlled formats. Each agent receives the local natural-language order. The dispatcher receives only the resulting resource demands, declared values, order and residual budgets. All policies see byte-equivalent structured inputs within a batch. The oracle is exhaustive only over the current batch and has no extra state.
- Each plan consumes 0–9 service slots per link. Replicas may travel on different links. A catalog is generated independently of model outputs. Each of three links has 48 packet slots per frame, with 30 protected in the primary setting. Total load above 18 on any one link breaches the reservation. Since twice nine is 18, pairwise safety at the primary budget follows by design. A batch contains six plans and has 64 possible admission subsets.
- Agent choices come from actual local GGUF inference. The primary task restricts the action space to the A and B next tokens, with separate paired changes of evidence and labels. A separately authored synthetic challenge measures transfer. The 8B extension generates JSON without a grammar, retries or label injection. Model inference is sequential. Simultaneous commitments are separately exercised using real local worker threads and a forced read barrier. Packet effects are simulated with three independent queues. No physical infrastructure, human operations or live network are involved.
- See [protocol](protocol.md) for scope and exploratory additions, [policies](solvers.md), [queue semantics](packets.md) and [concurrent validation](atomic.md). These notes are an internal record, not a timestamped preregistration.

## Rebuild the tables offline

In an empty directory extract the archive and enter L5E. On Linux with Bash, CPython 3.12, sha256sum and diff, no model install is needed. The verification starts with the supplied raw records. The temporary output directory is removed after the comparison.

```bash
cd L5E
export P=python3.12
bash replay.sh
"$P" -B viewer.py outputs local_view.html
"$P" -B compare.py raw 4
```

Open local_view.html offline. Select a site, model and policy. Lake shows the effect of changing just the final piece of evidence on work order 14. To keep another copy of the tables use `python3.12 -B analyze.py raw second_copy` where second_copy must not exist.

## Repeat the live measurements

Use Linux x86_64, CPython 3.12 with venv, gcc, g++, make, pip, curl, util-linux and Bash. The original machine exposed AMD EPYC 9V74, 9 vCPUs, Debian 13, GCC 14.2 and Python 3.12.16. Allow 16 GB free disk and preferably 12 GB of RAM. The two builds use the same release of llama-cpp-python. The fast build requires AVX-512 including VNNI, VBMI and BF16. The base build requires AVX2, FMA, F16C and BMI2. Weights are not redistributed. Read the model terms at the repositories in MODELS.tsv. Setup and model download need public internet unless the dependencies are already available. Inference and simulation are local with no paid API.

```bash
set -euo pipefail
export P=python3.12
"$P" -c 'import os;print(sorted(os.sched_getaffinity(0)))'
bash setup.sh both
"$P" -B fetch.py models
"$P" -B fetch.py models --verify-only
export CPU8=0-7 CPU4=0-3 CPU1=8
bash fresh.sh models run1
"$P" -B compare.py run1/raw 4
```

The fresh script specifies every stage, argument, order and environment setting. Use CPU1=0 for an eight-vCPU host. Replace the affinity lists when the exposed CPU indices differ. To use compatible existing environments set FASTPY and BASEPY to the respective Python executables. To measure an AVX2-only host, use the following separate protocol in a new copy of the archive.

```bash
export P=python3.12
source environment.sh
bash setup.sh base
"$P" -B fetch.py models 4i SmolLM2 Phi
mkdir host_b
for model in 4i SmolLM2 Phi; do
  OMP_NUM_THREADS=4 taskset -c 0-3 env/base/.venv/bin/python -B collect.py models host_b "$model" 4 hardware
done
"$P" -B compare.py host_b 4
```

A new host or build can change the logits, choices, timings, thread order and derived metrics. The two original profiles share one virtual host and change thread counts and instruction sets jointly. They do not isolate either factor. The 24-ticket subset is unbalanced with 15 A keys. Do not compare full autoregressive generation times to cached, two-option scoring times. No equal-latency claim is made for the admission algorithms.

## Data and interpretation

The raw directory includes complete formatted prompts, logit pairs, action choices, per-call timings, runtime metadata, generated JSON responses, and commit traces. Files named by model, thread count and section use 4i for Qwen3-4B-Instruct-2507, Phi for Phi-3.5-mini-instruct and SmolLM2 for the 1.7B instruction model. Generation uses Qwen3-8B.

- **requests, catalog, decisions, semantics, by_kind** cover the work orders, options and observed behaviour. A correct pair requires both answers. The template parser abstains outside its grammar. A and B are both authorized. Only one matches current intent.
- **primary, all_batches, summary** show the six-way main comparison and sweeps. Filter actor to 4i, SmolLM2 and Phi for the main figures. Fixed choices, the parser and profile controls are separate. Width 1, 2, 3 and 6 partitions reuse the same actions. At residual 48 there is no protected demand, so a protected loss rate is undefined. The severe proxy requires at least 10% expiration on each of at least two protected links.
- **hardware, hardware_network, generation, open_challenge** cover the paired small hardware profile, separate JSON dispatch and the extra transfer items.
- **intent_only, counterfactual, assignment_space** distinguish wrong interpretations from collective failure. Removing all semantically wrong actions is a retrospective diagnostic. Uniform weighting over 64 A/B profiles per site gives 877/1,024 over budget. This high structural reference rate rules out a simple claim of model-specific causation.
- **paired, mappings, drift** include 10,000 site-cluster resamples, 32 secondary catalog seeds and demand shock diagnostics. The bootstrap pools actors within sites. These are descriptive intervals over the designed workload, not estimates of real incident frequency. Declared value and value of correctly understood plans differ. Neither is a measured societal loss.
- **commits, single_cpu** check the full thread histories under two affinity masks from the same host. The one-vCPU probe used the ninth vCPU during separate model work. Compare invariant failures, not wall-clock speeds.

All results concern this controlled setting. Local action validity, correct interpretation, aggregate budget safety and protected traffic delivery are four distinct endpoints.
