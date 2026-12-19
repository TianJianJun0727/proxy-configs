#!/usr/bin/env python3
"""Build Egern rule sets from explicitly configured upstream URLs."""
import bisect
import concurrent.futures
import ipaddress
import json
import pathlib
import re
import sys
import urllib.request
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'rules/egern/sources.json'
OUTPUT = ROOT / 'rules/egern/generated'
KEYS = ('domain_set', 'domain_suffix_set', 'domain_keyword_set', 'domain_wildcard_set', 'domain_regex_set', 'ip_cidr_set', 'ip_cidr6_set', 'asn_set', 'url_regex_set', 'user_agent_set')


def fetch(item):
    name, url = item
    if not isinstance(url, str) or not url.startswith('https://'):
        raise ValueError(f'{name}: only HTTPS URLs are supported')
    req = urllib.request.Request(url, headers={'User-Agent': 'Egern-Rule-Builder/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            data = res.read(20_000_001)
    except Exception as exc:
        raise ValueError(f'{name}: failed to fetch {url}: {exc}') from exc
    if len(data) > 20_000_000:
        raise ValueError(f'{name}: source exceeds 20 MB')
    # Some upstreams contain bare percent-encoded list entries, invalid YAML.
    text = data.decode('utf-8-sig')
    text = re.sub(r'(?m)^(\s*- )(%[^\r\n]+)$', lambda m: m.group(1) + json.dumps(m.group(2), ensure_ascii=False), text)
    obj = yaml.safe_load(text)
    if not isinstance(obj, dict) or set(obj) - set(KEYS) - {'no_resolve'}:
        raise ValueError(f'{name}: unexpected rule format or keys')
    if not any(isinstance(obj.get(k), list) and obj[k] for k in KEYS):
        raise ValueError(f'{name}: empty rule set')
    if 'no_resolve' in obj and not isinstance(obj['no_resolve'], bool):
        raise ValueError(f'{name}: invalid no_resolve')
    for k in KEYS:
        values = obj.get(k, [])
        if not isinstance(values, list) or any(not isinstance(v, (str, int)) or isinstance(v, bool) for v in values):
            raise ValueError(f'{name}: invalid {k}')
        obj[k] = [str(v) for v in values]
    return name, obj


def compact_networks(values):
    # Canonicalize network address, then remove subnets already covered by larger networks.
    nets = sorted({ipaddress.ip_network(v, strict=False) for v in values}, key=lambda n: (int(n.network_address), n.prefixlen))
    kept = []
    for n in nets:
        if not kept or not n.subnet_of(kept[-1]):
            kept.append(n)
    return [str(n) for n in kept]


def build(names, sources):
    merged = {k: set() for k in KEYS}
    flags = set()
    before = 0
    for name in names:
        obj = sources[name]
        if obj['ip_cidr_set'] or obj['ip_cidr6_set']:
            flags.add(obj.get('no_resolve', False))
        for k in KEYS:
            before += len(obj[k]); merged[k].update(obj[k])
    if len(flags) > 1:
        raise ValueError('IP sources have conflicting no_resolve settings')
    suffixes = merged['domain_suffix_set']
    def covered(value, proper=False):
        parts = value.split('.')
        return any('.'.join(parts[i:]) in suffixes for i in range(1 if proper else 0, len(parts)))
    merged['domain_set'] = {v for v in merged['domain_set'] if not covered(v)}
    merged['domain_suffix_set'] = {v for v in suffixes if not covered(v, True)}
    result = {}
    if flags == {True}: result['no_resolve'] = True
    for k in KEYS:
        if merged[k]:
            result[k] = compact_networks(merged[k]) if k in ('ip_cidr_set', 'ip_cidr6_set') else sorted(merged[k])
    after = sum(len(v) for v in result.values() if isinstance(v, list))
    return result, before, after


def main():
    config = json.loads(CONFIG.read_text())
    sources, groups = config['sources'], config['groups']
    if not isinstance(sources, dict) or not isinstance(groups, dict) or not groups:
        raise ValueError('invalid sources or groups')
    for group, names in groups.items():
        if not re.fullmatch(r'[A-Za-z0-9_-]+', group) or not isinstance(names, list) or not names or len(names) != len(set(names)):
            raise ValueError(f'invalid group: {group}')
        if any(n not in sources for n in names): raise ValueError(f'{group}: unknown source')
    needed = {n for names in groups.values() for n in names}
    fetched = {}
    errors = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(fetch, (n, sources[n])): n for n in sorted(needed)}
        for future in concurrent.futures.as_completed(futures):
            try:
                name, obj = future.result()
                fetched[name] = obj
                print('Fetched', name, flush=True)
            except Exception as exc:
                errors.append(str(exc))
                print(f'Upstream error: {exc}', file=sys.stderr, flush=True)
    if errors:
        raise ValueError(f'{len(errors)} upstream source(s) failed; no outputs updated')
    results = {}
    for group, names in groups.items():
        result, before, after = build(names, fetched)
        results[group] = '# Generated from configured upstreams. Do not edit.\n' + yaml.safe_dump(result, allow_unicode=True, sort_keys=False, width=1000)
        print(f'{group}: {before} -> {after} rules ({before-after} removed)', flush=True)
    # Build all outputs successfully before touching any existing published file.
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for group, content in results.items():
        path = OUTPUT / f'{group}.yaml'
        tmp = path.with_suffix('.yaml.tmp')
        tmp.write_text(content, encoding='utf-8')
        tmp.replace(path)

if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print(f'Build failed: {exc}', file=sys.stderr)
        sys.exit(1)
