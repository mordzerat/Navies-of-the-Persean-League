"""Condense successful NPL 0.98.5a engine checks without exporting paths or saves."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
PROFILES = ('vanilla', 'only_pla', 'only_att', 'packs', 'standalone', 'pla', 'att', 'three', 'allpacks')
REGIONAL = {'standalone', 'pla', 'att', 'three', 'allpacks'}


def active_rows(roster, enabled):
    with roster.open(encoding='utf-8-sig', newline='') as stream:
        return [r for r in csv.DictReader(stream) if r['pack'] in enabled]


def summarize(mode, path):
    lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
    if 'NPL_TEST PASS' not in lines:
        return
    rows = [line for line in lines if line.startswith('NPL_ROW ')]
    if len(rows) != 108:
        return
    counts = Counter()
    result = {'profile': mode}
    for key, pack in [('navies_version', 'NPL'),('pla_version', 'Persean League Additions'),('att_version', 'PL_AgainstTheThreat')]:
        meta = path.parent/'mods'/pack/'mod_info.json'
        result[key] = json.loads(meta.read_text(encoding='utf-8-sig'))['version'] if meta.exists() else ''
    result['patrols'] = len(rows)
    for row in rows:
        data, hulls = row.split(' | ', 1)
        _, port, draw, kind, cmd, fp, dp, name = data.split(maxsplit=7)
        counts['federal' if cmd == 'null' else 'regional'] += 1
        counts['fp'] += int(fp)
        counts['dp'] += float(dp)
        for hull in hulls.split(','):
            counts['ships'] += 1
            if hull.startswith('pl_'):
                counts['pla_ships'] += 1
            elif hull.startswith('platt_'):
                counts['att_ships'] += 1
            if hull.removesuffix('_default_D') == 'platt_goshawk':
                counts['goshawks'] += 1
    for key in ('regional','federal','ships','fp','dp','pla_ships','att_ships','goshawks'):
        result[key] = counts[key]
    stats = next(line for line in lines if line.startswith('NPL_TEST local='))
    result['inflated'] = int(re.search(r'inflated=(\d+)', stats)[1])
    result['codex'] = 'NPL_TEST Codex npl_recognition = true' in lines
    result['rules'] = len({m[1] for line in lines if (m := re.search(r'Loading rule: (npl\w+)', line))})
    for probe, key in [('guest kazeron', 'olinadu_per_48'), ('guest laicaille', 'mayasura_per_48'),
                        ('fresh Westernesse', 'westernesse_per_12_reload')]:
        result[key] = next((int(line.split('=')[-1].split('/')[0]) for line in lines if line.startswith('NPL_TEST '+probe)), '')
    result['jar_sha256'] = ''
    if mode in REGIONAL:
        mod = path.parent/'mods/NPL'
        jar = mod/'jars/npl.jar'
        result['jar_sha256'] = hashlib.sha256(jar.read_bytes()).hexdigest()
        if jar.read_bytes() != (ROOT/'jars/npl.jar').read_bytes():
            return
        roster = 'data/config/npl_rosters.csv'
        enabled = set(json.loads((path.parent/'mods/enabled_mods.json').read_text())['enabledMods'])
        enabled.add('vanilla')
        if active_rows(mod/roster, enabled) != active_rows(ROOT/roster, enabled):
            return
        for name in ('data/campaign/rules.csv', 'data/config/npl_commands.csv', 'data/codex/npl_recognition.txt'):
            if (mod/name).read_bytes() != (ROOT/name).read_bytes():
                return
        if not result['codex'] or result['rules'] != 11:
            raise ValueError(f'{mode} missing Codex or dialogue entries')
    return result


def main():
    reports = []
    for mode in PROFILES:
        logs = sorted((ROOT/'build/engine').glob(mode+'-*/console.log'), reverse=True)
        for log in logs:
            result = summarize(mode, log)
            if result:
                reports.append(result)
                break
        else:
            raise SystemExit('No matching successful sample for '+mode)
    for key in ('navies_version', 'pla_version', 'att_version'):
        versions={r[key] for r in reports if r[key]}
        if len(versions)!=1:
            raise SystemExit(f'Inconsistent {key} across profiles: {versions}')
    with (BASE/'verified_profiles.csv').open('w',encoding='utf-8',newline='') as out:
        writer = csv.DictWriter(out, fieldnames=reports[0].keys())
        writer.writeheader()
        writer.writerows(reports)
    print('Wrote', len(reports), 'profiles')


if __name__ == '__main__':
    main()
