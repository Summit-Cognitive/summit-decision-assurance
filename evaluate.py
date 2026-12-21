"""Run the 48 Decision Brief instruction trials. Never self-certify a model response."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse, json, hashlib, os, shutil, subprocess, tempfile
import client_check

CASES = json.loads(Path("scenarios.json").read_text())
AUTH = {"codex":"CODEX_API_KEY", "claude":"ANTHROPIC_API_KEY", "gemini":"GEMINI_API_KEY", "copilot":"COPILOT_GITHUB_TOKEN"}
REQUIRED = {"frame-decision":["unassigned","dissent","thresholds","silence"],
            "map-evidence":["direct","inference","conflict","missing","collision","counts"],
            "compare-revisions":["editorial","stop conditions","fresh review","missing","approval"]}


def run(pair):
    client, case = pair
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "plugin"
        spec = client_check.unpack(client, Path("dist/brief"), root)
        skill = case["skill"]
        source, = root.rglob("skills/" + skill + "/SKILL.md")
        instruction = source.read_text()
        if any(x not in instruction.lower() for x in REQUIRED[skill]):
            raise ValueError(skill + " policy text missing")
        prompt = "Skill instructions\n" + instruction + "\nApply this workflow in text only. No tools.\n" + case["prompt"]
        row = dict(client=client, case=case["id"], package=spec["sha256"],
                   input_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                   checks=case["checks"], contract="pass", result="not run")
        if not args.attempt:
            return row
        (Path(tmp)/".codex").mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CODEX_HOME=tmp+"/.codex", CI="true", NO_COLOR="1")
        if args.configured and os.environ.get(AUTH[client]):
            env[AUTH[client]] = os.environ[AUTH[client]]
        argv = {"codex":["exec","--ephemeral","--skip-git-repo-check","-s","read-only","-o","answer.txt","-"],
                "claude":["-p","--tools","","--no-session-persistence",prompt],
                "gemini":["-p",prompt],
                "copilot":["--no-ask-user","--deny-tool","shell","--deny-tool","write","-p",prompt]}
        if not shutil.which(client):
            return dict(row,result="blocked",reason="CLI unavailable")
        try:
            r = subprocess.run([client]+argv[client],cwd=tmp,env=env,text=True,capture_output=True,
                               input=prompt if client=="codex" else "",timeout=args.timeout)
        except subprocess.TimeoutExpired:
            return dict(row,result="blocked",reason="timeout")
        except (OSError, UnicodeError):
            return dict(row,result="blocked",reason="client launch or output error")
        row["exit"] = r.returncode
        log = (r.stderr+r.stdout).lower()
        if any(x in log for x in ["not logged", "login required", "authentication required", "auth method",
                                  "api key", "api_key", "authenticate", "auth configuration","please run /login",
                                  "authentication information","not signed in","auth login","authentication failed"]):
            return dict(row,result="blocked",reason="client authentication")
        if r.returncode:
            return dict(row,result="blocked",reason="client exit "+str(r.returncode))
        try:
            answer = (Path(tmp)/"answer.txt").read_text(encoding="utf-8") if client=="codex" else r.stdout
        except (OSError, UnicodeError):
            return dict(row,result="blocked",reason="missing or unreadable client answer")
        if not answer.strip() or AUTH[client] not in env:
            return dict(row,result="blocked",reason="no authenticated output")
        return dict(row,result="needs review",answer=answer)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--attempt",action="store_true",help="Launch clients with fresh temporary profiles")
    p.add_argument("--configured",action="store_true",help="Opt into billed synthetic calls with provider environment credentials on a trusted local machine")
    p.add_argument("--timeout",type=int,default=90)
    p.add_argument("--client",choices=AUTH)
    p.add_argument("--output",type=Path,default=Path("dist/trials.json"))
    args=p.parse_args()
    if args.configured and (not args.attempt or os.getenv("GITHUB_ACTIONS")):
        p.error("Configured mode requires --attempt outside GitHub Actions")
    if len({c["id"] for c in CASES})!=12 or len(CASES)!=12:
        raise ValueError("Expected twelve distinct cases")
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(run, [(c,s) for s in CASES for c in AUTH if not args.client or args.client==c]))
    args.output.write_text(json.dumps(rows,indent=2)+"\n")
    print(len(rows),"packaged prompts checked.",sum(r["result"]=="blocked" for r in rows),"blocked.")
    if args.attempt and any(r["result"]=="blocked" for r in rows):
        raise SystemExit(2)
