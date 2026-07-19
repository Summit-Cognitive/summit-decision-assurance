---
name: preflight-decision-receipt
description: Preflight a public or synthetic Decision Receipt Object Draft 1.0 with Summit Decision Assurance. Use when a user asks to validate a decision receipt's structure, identify missing sections, or prepare a receipt for review. Do not use with classified, regulated, sensitive-personal, or private operational data.
---

# Preflight Decision Receipt

Preflight a receipt without storing it or claiming that its evidence is true.

## Workflow

1. Confirm the input is public or synthetic. If its classification is unclear, ask the user to provide a synthetic or public-safe version. Do not send restricted or sensitive content.
2. Call `summit_public_capabilities` when the current session has not yet established the public profile. Confirm `profile` is `public-read-only-v1` and the preflight tool is listed.
3. If the user supplied a receipt object, preserve its values. Do not invent evidence, signatures, approvals, identities, or review outcomes to make it pass.
4. Call `summit_decision_receipt_object_draft_preflight` with the complete object in the `receipt` argument.
5. Report:
   - ready or not ready;
   - each issue, grouped by receipt section;
   - the smallest concrete correction for each issue;
   - the tool's scope limitations.
6. If asked to revise the object, change only fields the user can substantiate. Mark unresolved fields explicitly instead of fabricating them.

## Boundary

This is a structural preflight. It does not verify source truth, source quality, signatures, revocation, legal admissibility, policy compliance, or the quality of a human review.
