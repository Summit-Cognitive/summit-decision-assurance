---
name: check-governed-output
description: Check whether a public or synthetic agent output has complete claim, source, limitation, and human-review declarations using Summit Decision Assurance. Use before publishing reports, analyses, recommendations, or consequential agent outputs. Do not send claim text, source content, or sensitive data.
---

# Check Governed Output

Convert an output's evidence posture into declaration-only metadata and check it without sending the content itself.

## Workflow

1. Confirm the output is public or synthetic. If it contains restricted or sensitive information, stop and request a public-safe abstraction.
2. Identify at most 100 material claims. For each claim provide only:
   - a stable `claim_id`;
   - referenced `source_ids`;
   - confidence from 0 through 1;
   - status: `supported`, `inference`, or `unverified`.
3. Identify at most 100 sources and provide only a stable `source_id` for each. Do not transmit titles, URLs, excerpts, or source content.
4. Set `limitations_declared` only when the output actually states at least one material limitation.
5. Set `consequential` when the output could materially affect people, money, access, rights, safety, production systems, or external commitments. Set `human_reviewed` only when a human actually reviewed it.
6. Call `summit_governed_output_check` with `data_classification` set to `public` or `synthetic`.
7. Return the declaration readiness, all issues, and specific remediations. Keep unverified claims visible; do not silently upgrade their status.

## Boundary

This check validates identifiers and declarations only. It does not receive claim text or source content and does not verify truth, correctness, review performance, legal compliance, or policy compliance.
