"""Package the separate Summit Decision Brief product without a hosted dependency."""
import json
from pathlib import Path

from release import ROOT, digest, encode, package, required, validate_listing

NAME = 'summit-decision-brief'
CATALOG = 'summit-cognitive'
SOURCE = 'plugins/' + NAME
SKILLS = ('frame-decision', 'map-evidence', 'compare-revisions')


def build(out, root=ROOT):
    source = root / SOURCE
    manifest = json.loads((source / 'plugin.json').read_text())
    validate_listing(manifest)
    required(manifest['name'] == NAME, 'product identity')
    required(set(manifest['extensions']['com.openai']) == {'interface', 'publication'}, 'skills only')
    version = manifest['version']
    required(len(version.split('.')) == 3 and all(x.isascii() and x.isdigit()
             and str(int(x)) == x for x in version.split('.')), 'version')
    common = {}
    for skill in SKILLS:
        key = 'skills/' + skill + '/SKILL.md'
        data = (source / key).read_text()
        required(data.startswith('---\nname: ' + skill + '\ndescription: ') and
                 '\n---\n' in data[4:] and '## Example' in data, key)
        common[key] = data.encode()
    base = {k: manifest[k] for k in ('name', 'author', 'description', 'version')}
    required(json.loads((source / '.claude-plugin/plugin.json').read_text()) == base, 'Claude identity')
    product = {**common, 'plugin.json': encode(manifest),
               'assets/icon.svg': (source / 'assets/icon.svg').read_bytes()}
    claude = {**common, '.claude-plugin/plugin.json': encode(base)}
    allowed = set(product) | set(claude)
    actual = {p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
    required(actual == allowed, 'unexpected product file')
    catalog = {SOURCE + '/' + k: (source / k).read_bytes() for k in allowed}
    for path in ('.agents/plugins/marketplace.json', '.claude-plugin/marketplace.json'):
        catalog[path] = (root / path).read_bytes()
        info = json.loads(catalog[path])
        required(info['name'] == CATALOG and len(info['plugins']) == 1, path)
        entry = info['plugins'][0]
        src = entry['source']
        if path.startswith('.agents'):
            required(src['source'] == 'local', path)
            src = src['path']
        required(entry['name'] == NAME and src == './' + SOURCE, path)
    gemini = {**common, 'gemini-extension.json': encode({k: base[k] for k in
              ('name', 'description', 'version')})}
    packages = {'brief-openai': product, 'brief-claude': claude, 'brief-gemini': gemini,
                'summit-catalog': catalog}
    out.mkdir(exist_ok=True, parents=True)
    expected = {f'{key}-{version}.zip' for key in packages}
    required(all(p.name in expected or p.name == 'inventory.json' for p in out.iterdir()),
             'archive old brief build first')
    hashes = {}
    for key, files in packages.items():
        path = out / f'{key}-{version}.zip'
        package(files, path)
        hashes[path.name] = digest(path.read_bytes())
    (out / 'inventory.json').write_bytes(encode(dict(name=NAME, version=version, sha256=hashes)))
    return hashes


if __name__ == '__main__':
    print(json.dumps(build(ROOT / 'dist' / 'brief'), indent=2))
