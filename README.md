# Summit Decision Assurance Skills

Public-safe agent skills for using Summit Cognitive's read-only Decision Assurance service.

The service checks receipt structure and claim/source declarations. It cannot establish source truth, verify signatures, certify compliance or replace human judgment.

## Connection availability

The hosted preview is limited to approved Hyperagent callbacks and requires operator consent. Other clients need onboarding before connection. See [data handling and access](https://summitcognitive.ai/security/). For another client, contact [Summit support](mailto:brian@summitcognitive.ai) with the product name and its public documentation. Do not send keys or personal data. Installing skills alone does not grant access.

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

For GitHub Copilot CLI and Grok Build, extract the portable ZIP at a plugin root. The portable MCP manifest follows Agent Plugins 1.0.0. The OpenAI package includes the extra server authentication metadata required by its submission portal. Keep them separate. Test OAuth in every target client. A build alone does not establish compatibility.

## Check a release

1. Move any previous dist directory into the release archive first. Update VERSION using a three-part numeric version and review the changes against the previous release.
2. Test the four packages in clean clients. Connect through OAuth and check the exact tool inventory before using synthetic examples. Record the review prompts in review.json and the observed outcomes separately.
3. Run `python3 release.py --review evidence.json` with the fields documented in evidence.example.json. Keep internal evidence outside version control. Supply public HTTPS links with DNS names only. Manually check destination content and external reachability. For each non-URL check enter the ID of the relevant review record. Run once with the final URLs to get inventory_sha256, then bind the reviewed inventory by recording its digest and running again. The candidate manifest omits missing policy links to avoid substituting unrelated terms.
4. Confirm the SHA-256 inventory against the reviewed build. A successful check only confirms local evidence fields. Verify the supporting records, vendor scans, account ownership and release decision separately.

For a rollback, pause distribution in each affected portal and restore the last reviewed version where supported. Retest the remote service even when only server code changed. Publish a new version for immutable registry entries.
