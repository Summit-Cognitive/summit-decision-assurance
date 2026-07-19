---
name: prepare-agent-release-review
description: Run a public-safe release review that combines Summit Decision Receipt preflight with governed-output declaration checks. Use before an agent report, recommendation, decision artifact, or consequential output is released. Do not use this workflow as an approval, certification, or substitute for human judgment.
---

# Prepare Agent Release Review

Produce a bounded readiness review from the two public Summit checks.

## Workflow

1. Establish scope. Accept only public or synthetic inputs; request a redacted or synthetic substitute for anything sensitive.
2. Call `summit_public_capabilities`. Stop if the profile is not `public-read-only-v1`, the exact three public tools are not present, or the response describes a write-capable surface.
3. When a Decision Receipt Object Draft is present, follow `$preflight-decision-receipt` and retain every unresolved issue.
4. For the output itself, follow `$check-governed-output`. Send only declaration metadata, never claim text or source content.
5. Reconcile both results into one release review:
   - `ready_for_human_review`: both checks report no blocking declaration or structural issue;
   - `needs_revision`: one or more correctable issues remain;
   - `out_of_scope`: input classification or requested assurance exceeds the public profile.
6. List evidence gaps, required human decisions, and concrete next actions. For consequential output, require an actual human review declaration.

## Required wording

Describe a passing result as ready for human review, not approved, certified, compliant, admissible, or true. State that Summit's public checks do not validate source truth, signatures, revocation, policy compliance, legal admissibility, or human-review quality.
