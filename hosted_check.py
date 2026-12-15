"""Test the reviewed hosted package in a disposable CLI profile without signing in."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
import client_check as cli

NAME = "summit-decision-assurance"
FORMATS = {"claude": "claude", "codex": "openai", "copilot": "portable", "gemini": "gemini"}
PINNED = {'claude-0.1.0.zip': '7024389d8ca98cc2b448987b6ae0fe8b1eeaebce1cf3eaec695a630484be291c', 'gemini-0.1.0.zip': '4a1ac9e62b1225958627b5ea5576cbe8ce9fdff7b6454632376c6126716f147e', 'openai-0.1.0.zip': '7ebc201586d353a00923409cdc0763904f3b76ea96e388e021dc0e2bcb2ff002', 'portable-0.1.0.zip': '2ac1681b33f1bfd4b8508169d9b9918d177331ba5d0dc5534a6a46a802ca3005'}


def unpack(client, source, target):
    record = json.loads((source / "inventory.json").read_text())
    package = FORMATS[client] + "-" + record["version"] + ".zip"
    cli.require(package in PINNED, "review new package first")
    path = source / package
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    cli.require(PINNED[package] == digest == record["sha256"][package], "unreviewed content")
    dest = target
    if client == "codex":
        dest = target / "plugins" / NAME
        catalog = target / ".agents/plugins/marketplace.json"
        catalog.parent.mkdir(parents=True)
        spec = json.loads(Path(".agents/plugins/marketplace.json").read_text())
        spec["plugins"][0]["name"] = NAME
        spec["plugins"][0]["source"]["path"] = "./plugins/" + NAME
        catalog.write_text(json.dumps(spec))
    with zipfile.ZipFile(path) as archive:
        archive.extractall(dest)
    cli.require(len(list(dest.rglob("SKILL.md"))) == 3, "skills missing")
    return {"client": client, "package": package, "sha256": digest, "steps": []}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("client", choices=FORMATS)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cli.exercise(args.client, Path("dist"), args.output, name=NAME, loader=unpack, shared_check=False)
