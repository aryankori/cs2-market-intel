# AI intelligence contract

## Current state

The current insight layer is deterministic and template-based. It is not an LLM call. This is intentional: the first version prioritises reproducibility and makes the analytical assumptions inspectable.

## Future LLM boundary

The model is a narrative renderer over a validated evidence package. It is not a data collector, valuation engine, fee calculator, causal oracle or trading decision-maker.

A future input package should contain:
- asset identity and match confidence;
- observation IDs, source, type, value, currency and timestamp;
- metric definitions and deterministic calculation IDs;
- fee schedule IDs and assumption flags;
- freshness, quality and coverage flags;
- known risks and limitations.

Required output fields: `headline`, `summary`, `observations[]`, `calculations[]`, `hypotheses[]`, `risks[]`, `confidence`, `abstain` and `abstain_reason`.

## Non-negotiable rules

1. Numeric prices and margins must come from source observations or deterministic calculations. The LLM must not recompute them.
2. Every factual claim must reference evidence IDs. Unsupported causes belong in `hypotheses` and must be labelled unverified.
3. An ask or historical median must never be described as an executable bid.
4. Missing, stale, conflicting or low-confidence inputs reduce confidence or force abstention.
5. No attribution to updates, influencers, manipulation or external events without corroborating evidence.
6. Preserve source timestamps and distinguish observation time from report-generation time.
7. Validate model output against a strict schema and reject unknown evidence references.
8. Do not send account credentials, wallet secrets or unrelated personal information to the model.

## Evaluation before release

Test missing fees, stale listings, variant mismatch, sale median versus bid divergence, thin liquidity, a rapid drawdown, currency mismatch, duplicates, suspicious outliers and “cause unknown” cases. Measure evidence coverage, unsupported factual claims, unsupported numeric claims, abstention precision and analyst usefulness. The target for unsupported numeric margin claims is zero.
