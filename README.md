# Summit Decision Assurance Skills

Public-safe agent skills for using Summit Cognitive's read-only Decision Assurance service.

The service checks receipt structure and claim/source declarations. It cannot establish source truth, verify signatures, certify compliance or replace human judgment.

## Install

```sh
npx skills add https://github.com/Summit-Cognitive/summit-decision-assurance --skill preflight-decision-receipt
npx skills add https://github.com/Summit-Cognitive/summit-decision-assurance --skill check-governed-output
npx skills add https://github.com/Summit-Cognitive/summit-decision-assurance --skill prepare-agent-release-review
```

The skills use Summit's isolated public MCP profile at `https://public-mcp.summitcognitive.ai/mcp`.

Only public or synthetic data belongs on this surface. Do not send classified, regulated, sensitive-personal, customer-confidential, credential, or private operational data.

## Build and test

Run `python3 release.py` with Python 3.11 or newer. The build uses only the standard library and writes versioned candidate archives, a remote registry draft and a checksummed inventory to `dist/`. Run `python3 -m unittest -v` for regression checks. No build publishes or installs a plugin.

The source of the three skills is `skills/`. Each candidate adds a public profile check. For Gemini CLI, extract the Gemini archive into a dedicated extension root before testing. For Claude Code, load the extracted Claude directory as a plugin. For ChatGPT and Codex, use the OpenAI ZIP with the remote MCP server included from the first upload.

## Check a release

1. Update VERSION using a three-part numeric version and review the changes against the previous release.
2. Test the three packages in clean clients. Connect through OAuth and check the exact tool inventory before using synthetic examples. Record the review prompts in review.json and the observed outcomes separately.
3. Run `python3 release.py --review evidence.json` with the fields documented in evidence.example.json. Keep internal evidence outside version control. Supply public URLs only. The candidate manifest omits missing policy links to avoid substituting unrelated terms.
4. Confirm the SHA-256 inventory against the reviewed build. A successful check only confirms local evidence fields. Verify the supporting records, vendor scans, account ownership and release decision separately.

For a rollback, pause distribution in each affected portal and restore the last reviewed version where supported. Retest the remote service even when only server code changed. Publish a new version for immutable registry entries.
