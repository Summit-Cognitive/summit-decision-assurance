# Summit Decision Assurance Skills

Public-safe agent skills for using Summit Cognitive's read-only Decision Assurance service.

The service checks receipt structure and claim/source declarations. It does not store inputs, verify source truth, certify compliance, or replace human judgment.

## Install

```sh
npx skills add https://github.com/TopicalitySummit/summit-decision-assurance --skill preflight-decision-receipt
npx skills add https://github.com/TopicalitySummit/summit-decision-assurance --skill check-governed-output
npx skills add https://github.com/TopicalitySummit/summit-decision-assurance --skill prepare-agent-release-review
```

The skills use Summit's isolated public MCP profile at `https://public-mcp.summitcognitive.ai/mcp`.

Only public or synthetic data belongs on this surface. Do not send classified, regulated, sensitive-personal, customer-confidential, credential, or private operational data.
