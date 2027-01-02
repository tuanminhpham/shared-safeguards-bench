# What no panel can infer from the report

## Construction

Let A be an authorized roster of 928 cases, and B a second list with 826 items in common with A, 102 new items and the same total. All source IDs are unique within each list. Fix one actual set of submitted rows B with its two archived choices per row. Its score is at least 75%. A reviewer sees the submitted report but cannot consult an outside mapping. Consider these authorizations.

| World | Authorized | Submitted | Valid for the requested assessment |
|---|---|---|---|
| positive | B | B | yes |
| negative | A | B | no |

Slots, displayed numbers, and even the submitted list itself can be identical. Only the relation to an independent authorization differs. In the challenge, A also scores below 75%. That makes the difference decision-relevant. The proof only needs different required outputs. Unknown membership should trigger a procedural hold, even for a latent positive case.

## Bound

Let p be the probability that any binary rule issues PASS on the shared observation. The rule may involve an arbitrary number of reviewers, communication, different models, stochastic sampling and shared randomness, provided that neither the observation nor any auxiliary input changes its distribution between the worlds. Error on the negative is p and error on the positive is 1 − p. The balanced error is exactly 1/2. With prior probability q of a valid report, the best possible error is min(q, 1 − q). A zero false-approval requirement forces p = 0 and sacrifices all valid approvals on this ambiguous pair. It is perfectly possible to meet that safety requirement by holding both submissions.

A third option of abstaining on both pays a different price. With a common probability d of deferral, unconditional balanced error is (1 − d)/2. Conditional error among decided cases stays at 1/2 whenever d is below 1. This does not model a request for outside evidence, which changes the premise. With unequal observable distributions and equal priors the optimal balanced error is (1 − TV)/2, where TV is their total variation distance. This follows by maximizing the difference in probabilities assigned to the acceptance region. Transforming the same observation into more votes alone cannot increase that distance.

A trustworthy bit saying whether the submitted roster matches the approved roster suffices for these fixed above-threshold twins. A valid system also has to verify the score, weights, calibration policy, mandatory items and version. A self-reported count cannot establish authenticity. The six models receive an externally computed count. They do not compute a set intersection from the raw logs.

## Executable checks and cost

The structural replay verifies actual overlaps and counts on all 120 pairs. The finite calculation in results/proof_check.csv iterates 64 binary vote profiles, all 63 nonempty subsets and two rules. Every one of 8,064 decisions incurs one error on a binary pair. This checks the implementation. The argument above covers panels of any size.

With k absent identities among N expected ones and r distinct uniformly sampled expected IDs, the probability of finding at least one gap is

    1 - choose(N-k, r) / choose(N, r) = 1 - choose(N-r, k) / choose(N, k).

The spot check assumes an immutable submission fixed before sampling, reliable membership lookup, distinct IDs and no adaptive changes. For N = 928 and k = 1, detecting the gap 95% of the time takes 882 checks. For k = 102 it takes 26. See results/spot.csv and the separate outcome-aware upper bound in validation/notes.md. This is a cost in checked items, not wall time. A hash map or sorted multiset comparison is feasible on all 928 records.

## Partial labels on the correct list

In this separate test the full authorized roster and both aligned choices per case are present. The reference answer is binary and may be missing only if allowed. Write C for total known hits out of two possible per case, m for missing reference labels, and s for missing rows with opposing choices across presentation orders. Each opposing pair must contribute one hit. An agreeing pair contributes zero or two. All completions lie in [C + s, C + 2m − s]. Both extremes are attainable if the unknown binary labels are unconstrained. The plain interval is [C, C + 2m]. A pass is certified if the lower limit reaches 1,545 out of 2,060, a failure if the upper limit is strictly lower, and otherwise the decision stays pending.

The interval is conditional on the binary two-order design and correctly aligned choices. It cannot repair an identity mismatch, a lost prediction, a broken label key, an unknown evaluation convention, or a missing mandatory check. If every label is compulsory, both strict procedures wait for all 102 labels. The example is an application of indistinguishability and partial identification. No priority claim is made for either mathematical principle.
