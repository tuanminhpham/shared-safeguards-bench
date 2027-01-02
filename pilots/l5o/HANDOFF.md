# Pilot L5O | Shadow evaluation decision record
Proposed confirmation template. No operator, permission or outcome is assumed. Record an immutable dated copy before revealing results. Use only isolated, non-operational replicas. Collect no raw prompts, secrets or personal identifiers.

## Before opening the holdout

- Designate the workflow owner by role, allowed scope, expiry date, purpose and data deletion period.
- State the specific upgrade, the existing workflow, any synchronous barrier, which decisions depend on the result, and the reason the workflow might experience simultaneous demand. Identify the person with the power to change the setting. Record their initial decision and its expected consequences.
- Specify the authorized version, the required evidence IDs in each workflow, their dependencies and an independently executable hold rule. Define timing from a common monotonic clock. Log when the evidence first became available, when the hold became mandatory, and when the read could have occurred.
- Choose the primary load, deadline, budget including signal acquisition, throughput floor, allowed risk, confidence procedure, non-reusable split, effective sample size, and fallback for missing observations before unblinding. Never choose a numerical risk threshold from the outcomes below.
- Separate natural traffic and seeded errors. Record permission before observation. Include ordinary passing cases. Never send a real stop, start or release request from this experiment.

## Per-event record

Use a local pseudonymous run ID, evidence ID, parent evidence IDs, clock domain, policy version, task family and source. Log wave, arrival, queue, service, mandatory hold time and reason, detector flag and time, effective hold time, first read and receipt, child job IDs and receipts, release time and final disposition. Include uncensored valid work, false holds, missingness reason, actual resource use, and independently adjudicated truth. Keep the adjudication hidden from the scheduler.

## After both versions run

1. On each root episode, compare uniform and demand-linked timing with identical stop instructions in separate replicas. The operational replay must use actual alerts, including silence. Check every newly exposed mandatory evidence ID on both workflows. Distinguish invalid use, blocked use, waiting, no demand, missing telemetry and no real access path.
2. For a candidate decision error, rerun with only the defective evidence corrected. Record whether this changes permission to proceed. Keep unchanged outcomes, multiple causes and unresolvable cases in the denominator ledger.
3. Record the decision before the study and after showing results, the owner's reason, and any action actually taken. Validate the resulting configuration on a subsequent time window. Retain negative results and the strongest cheap comparator.
4. State what can be published, if anything. A researcher's own test on a second tool is not external adoption.
