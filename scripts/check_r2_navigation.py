"""Check the R2 case and module indexes and emit the derived structure inventory."""

import json
from pathlib import Path
import re
import sys

from agensi_audit_and_pack import REQUIRED, audit, git
from host_contract import ROUTES, explicit_anchors, prose, validate_reference


CASE_ROOT = 'references/06_cases/'
CASE_INDEX = CASE_ROOT + 'case_index.md'
MODULE_SUMMARY = 'references/MODULE_SUMMARY.md'


def route_fragments(markdown):
    chapter = prose(markdown)
    target = r'((?:[^/\s`()#][^\s`()#]*\.md)?#[\w-]+)'
    return re.findall(rf'\]\({target}\)', chapter) + re.findall(rf'`{target}`', chapter)


def check_navigation(texts):
    errors = []
    structure = {}
    modules = {}
    case_counts = {}
    cases = {}
    for path, markdown in sorted(texts.items()):
        if not path.startswith('references/') or not path.endswith('.md'):
            continue
        chapter = prose(markdown)
        structure[path] = {
            'headings': re.findall(r'^#{1,6} (.+)$', chapter, re.M),
            'anchors': explicit_anchors(markdown),
        }
        if path.count('/') > 1:
            module = path.split('/')[1]
            modules[module] = modules.get(module, 0) + 1
        if not re.fullmatch(CASE_ROOT + r'0[^/]+/case_[^/]+\.md', path):
            continue
        relative = path.removeprefix(CASE_ROOT)
        entries = re.findall(r'^<a id="(case-[a-z0-9-]+)"></a>\n## Case: (.+)$', chapter, re.M)
        case_counts[relative] = len(entries)
        if len(entries) != len(re.findall(r'^## Case: ', chapter, re.M)):
            errors.append(f'{path}: case heading missing its adjacent stable ID')
        if sorted(anchor for anchor, _ in entries) != sorted(
            anchor for anchor in structure[path]['anchors'] if anchor.startswith('case-')
        ):
            errors.append(f'{path}: stable case ID does not precede a case heading')
        for anchor, title in entries:
            if anchor in cases:
                errors.append(f'{path}: duplicate case ID {anchor}')
            cases[anchor] = {'path': path, 'title': title}

    module_rows = re.findall(r'^- `([^\n`]+)`: (\d+) files$', prose(texts[MODULE_SUMMARY]), re.M)
    if sorted(module_rows) != sorted((path, str(count)) for path, count in modules.items()):
        errors.append(f'{MODULE_SUMMARY}: module counts differ from the reference inventory')
    case_index = prose(texts[CASE_INDEX])
    case_rows = re.findall(r'^\| `([^\n`]+)` \| (\d+) \|', case_index, re.M)
    if sorted(case_rows) != sorted((path, str(count)) for path, count in case_counts.items()):
        errors.append(f'{CASE_INDEX}: case counts differ from the case headings')
    links = re.findall(r'^- \[([^\n\]]+)\]\(([^\s()]+)#(case-[a-z0-9-]+)\)$', case_index, re.M)
    expected = [(case['title'], case['path'].removeprefix(CASE_ROOT), anchor)
                for anchor, case in cases.items()]
    if sorted(links) != sorted(expected):
        errors.append(f'{CASE_INDEX}: case links differ from the anchored headings')

    routes = route_fragments(texts[ROUTES])
    for route in routes:
        try:
            validate_reference(texts, ROUTES, route)
        except ValueError as exc:
            errors.append(str(exc))
    return errors, {
        'reference_count': len(structure),
        'module_counts': modules,
        'case_counts': case_counts,
        'cases': cases,
        'route_fragment_occurrences': len(routes),
        'route_fragment_targets': len(set(routes)),
        'reference_structure': structure,
    }


def main():
    root = Path(__file__).resolve().parents[1]
    tracked = git(root, 'ls-files', '-z').decode('utf-8').split('\0')
    blobs = {name: (root / name).read_bytes() for name in tracked
             if name in REQUIRED or name.startswith('references/')}
    errors, _, characters = audit(blobs)
    index_errors, inventory = check_navigation({
        name: data.decode('utf-8') for name, data in blobs.items() if name.endswith('.md')
    })
    errors.extend(index_errors)
    print(json.dumps({
        'status': 'FAIL' if errors else 'PASS',
        'scope': 'tracked working-tree contents',
        'package_file_count': len(blobs),
        'package_utf16_units': characters,
        'errors': errors,
        **inventory,
    }, ensure_ascii=False, indent=2))
    return bool(errors)


if __name__ == '__main__':
    sys.exit(main())
