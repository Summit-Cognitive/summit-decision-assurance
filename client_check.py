"""Exercise one Decision Brief archive in a fresh client home. No prompts or inference."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

NAME = "summit-decision-brief"
# Reinspect the four files before changing this digest. Do not trust arbitrary build outputs.
REVIEWED_GEMINI = "9fb2768696f03b070b7b7fd9b16f48089722e4289a8ab5cc8073be7decd5fdca"
CATALOG = "summit-cognitive"
PACKAGES = {"codex": "summit-catalog", "claude": "brief-claude",
            "gemini": "brief-gemini", "copilot": "brief-openai"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unpack(client, source, target):
    record = json.loads((source / "inventory.json").read_text())
    require(record["name"] == NAME, "wrong plugin")
    name = PACKAGES[client] + "-" + record["version"] + ".zip"
    require(Path(name).name == name, "invalid archive name")
    archive = source / name
    expected = record["sha256"][name]
    require(hashlib.sha256(archive.read_bytes()).hexdigest() == expected, "archive changed")
    if client == "gemini":
        require(expected == REVIEWED_GEMINI, "Gemini package needs a fresh content review")
    skills = {"skills/" + s + "/SKILL.md" for s in
              ("frame-decision", "map-evidence", "compare-revisions")}
    portable = skills | {"plugin.json", "assets/icon.svg"}
    claude = skills | {".claude-plugin/plugin.json"}
    allowed = {
        "codex": {"plugins/" + NAME + "/" + p for p in portable | claude}
                 | {".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"},
        "copilot": portable, "claude": claude, "gemini": skills | {"gemini-extension.json"}
    }
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist()) == len(allowed[client]) and
                set(z.namelist()) == allowed[client], "unexpected archive layout")
        for path in z.namelist():
            if path.endswith(".json"):
                data = json.loads(z.read(path))
                if path.endswith("marketplace.json"):
                    require(data["name"] == CATALOG and len(data["plugins"]) == 1, "bad catalog")
                    entry = data["plugins"][0]
                    pointer = entry["source"]
                    if isinstance(pointer, dict):
                        require(pointer["source"] == "local", "expected local package")
                        pointer = pointer["path"]
                    require(pointer == "./plugins/" + NAME and entry["name"] == NAME, "wrong catalog path")
                else:
                    require(data["name"] == NAME and data["version"] == record["version"], path)
                    require(set(data) <= {"name", "version", "description", "author", "$schema",
                                          "extensions"}, "unexpected manifest field")
        z.extractall(target)
    return {"client": client, "package": name, "sha256": expected, "steps": []}


def exercise(client, source, output, *, name=NAME, loader=unpack, shared_check=True):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        root = work / "plugin"
        result = loader(client, source, root)
        binary = shutil.which(client)
        require(binary, f"{client} is not installed")
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "CODEX_HOME": str(work / ".codex"),
               "CI": "true", "NO_COLOR": "1", "LANG": "C.UTF-8"}
        (work / ".codex").mkdir()

        def run(*args, reply=None):
            proc = subprocess.run([binary, *args], cwd=work, env=env, text=True,
                                  input=reply, stdin=subprocess.DEVNULL if reply is None else None,
                                  capture_output=True, timeout=90)
            print(client, *args, "exit", proc.returncode, flush=True)
            if proc.returncode:
                raise RuntimeError((proc.stdout + proc.stderr)[-1200:])
            result["steps"].append(" ".join(args).replace(str(root), "<plugin>"))
            if client == "gemini" and args[0] == "extensions":
                # Some releases send human-readable listings to stderr.
                listing = proc.stdout + "\n" + proc.stderr
                print(listing[-1200:], flush=True)
                return listing
            return proc.stdout

        result["client_version"] = run("--version").strip()[:150]
        if client == "codex":
            full = name + "@" + CATALOG
            run("plugin", "marketplace", "add", str(root), "--json")
            run("plugin", "add", full, "--json")
            installed = json.loads(run("plugin", "list", "--marketplace", CATALOG, "--json"))
            require(any(x["pluginId"] == full and x["installed"] and x["enabled"]
                        for x in installed["installed"]), "Codex plugin inactive")
            run("plugin", "remove", full, "--json")
            after = json.loads(run("plugin", "list", "--marketplace", CATALOG, "--json"))
            require(not any(x["pluginId"] == full and x["installed"] for x in after["installed"]), "still installed")
            run("plugin", "marketplace", "remove", CATALOG, "--json")
        elif client == "claude":
            run("plugin", "validate", str(root))
            market = work / "catalog"
            (market / ".claude-plugin").mkdir(parents=True)
            (market / "plugins").mkdir()
            shutil.copytree(root, market / "plugins" / name)
            spec = {"name": CATALOG, "owner": {"name": "Summit Cognitive"},
                    "plugins": [{"name": name, "source": "./plugins/" + name}]}
            (market / ".claude-plugin/marketplace.json").write_text(json.dumps(spec))
            run("plugin", "marketplace", "add", str(market))
            run("plugin", "install", name + "@" + CATALOG)
            require(name in run("plugin", "list"), "Claude plugin missing")
            run("plugin", "uninstall", name + "@" + CATALOG)
        elif client == "copilot":
            run("plugin", "install", "./plugin")
            require(name in run("plugin", "list"), "Copilot plugin missing")
            run("plugin", "uninstall", name)
        elif client == "gemini":
            # Accept only the reviewed temporary extension source in this fresh HOME.
            run("extensions", "install", str(root), "--consent", "--skip-settings", reply="y\n")
            require(name in run("extensions", "list"), "Gemini extension missing")
            installed = work / ".gemini" / "extensions" / name
            for src in root.rglob("*"):
                if src.is_file():
                    copy = installed / src.relative_to(root)
                    require(copy.is_file() and copy.read_bytes() == src.read_bytes(),
                            f"Gemini file mismatch: {src.relative_to(root)}")
            run("extensions", "uninstall", name)
            require(not installed.exists(), "Gemini extension remains after uninstall")
        if client in ("claude", "copilot"):
            require(name not in run("plugin", "list"), "still installed")
        if shared_check and client in ("claude", "copilot"):
            # Exercise the shared catalog as well as the vendor-specific package.
            shared = work / "shared"
            catalog_info = unpack("codex", source, shared)
            result["catalog_sha256"] = catalog_info["sha256"]
            if client == "claude":
                run("plugin", "marketplace", "remove", CATALOG)
            run("plugin", "marketplace", "add", str(shared))
            run("plugin", "install", name + "@" + CATALOG)
            require(name in run("plugin", "list"), "catalog plugin missing")
            run("plugin", "uninstall", name + "@" + CATALOG if client == "claude" else name)
        result["scope"] = "Local install, listing and removal only. No model request or store submission."
        output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("client", choices=sorted(PACKAGES))
    parser.add_argument("--source", type=Path, default=Path("dist/brief"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    exercise(args.client, args.source, args.output)
