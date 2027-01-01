"""Make portable reading copies of the two public draft graphs only.

No path arguments, traversal of user libraries or study database access.
Run without flags to check parity. --create only writes missing pages.
"""
from argparse import ArgumentParser
from pathlib import Path
import re

from study import read, validate

ROOT = Path(__file__).resolve().parent
CATEGORIES = {
    'Being': 'being',
    'Transformation': 'transformation',
    'Judgment': 'judgment',
    'Psychology · Shared fundamentals': 'mind',
    'Psychology · Comparative evidence': 'evidence',
    'Psychology · Historical and popular thought': 'history',
    'Psychology · Male': 'male',
    'Psychology · Female': 'female',
}


def heading_id(title):
    # The original public question titles are plain ASCII.
    return re.sub('[^a-z0-9 -]', '', title.lower()).replace(' ', '-')


def filename(topic):
    return 'questions-' + CATEGORIES[topic['category']] + '.md'


def link(topic):
    title = topic['title']
    return f'[{title}]({filename(topic)}#{heading_id(title)})'


def code(value):
    delimiter = '``' if '`' in value else '`'
    return delimiter + value + delimiter


def pages():
    for seed, title in [('core-study', 'Comparative readings'), ('psychology', 'Psychology')]:
        graph = read(ROOT / 'seeds' / (seed + '.json'))
        validate(graph, True)
        topics = {t['id']: t for t in graph['topics']}
        sources = {s['id']: s for s in graph['sources']}
        bibliography = 'sources-' + seed + '.md'
        intro = (f'[Study guides](index.md) · Reading copy of the public draft in `seeds/{seed}.json`. '
                 'The confidence labels belong to that draft. Check the cited passage and edition before relying on a claim.')
        if seed == 'core-study':
            intro += ' For later text revisions see the [line concordance](concordance.md).'
        for category in dict.fromkeys(t['category'] for t in topics.values()):
            group = [t for t in topics.values() if t['category'] == category]
            lines = ['# ' + category, intro, '\n'.join('- ' + link(t) for t in group)]
            for t in group:
                lines += ['## ' + t['title'], f"{t['status'].capitalize()} · `{t['id']}`"]
                for c in t['claims']:
                    s = sources[c['source']]
                    lines.append(f"**[{s['title']}]({s['url']})** · {c['anchor']}")
                    lines.append(c['body'])
                    detail = [f"[Edition and limits]({bibliography}#source-{s['id']})",
                              c['kind'], c['confidence'] + ' confidence', code(c['id'])]
                    if 'page' in c:
                        detail.append(f"local page or section {c['page']}")
                    if 'line' in c:
                        detail.append(f"line {c['line']} · {code(c['fragment'])}")
                    lines.append(' · '.join(detail))
                    if c.get('lead'):
                        lines.append('**Follow up** — ' + c['lead'])
                lines += ['**Comparison** — ' + t['tension'], '**Try it** — ' + t['exercise']]
                if t['links']:
                    lines.append('**Continue**\n\n' + '\n'.join('- ' + link(topics[i]) for i in t['links']))
            yield filename(group[0]), '\n\n'.join(lines) + '\n'

        lines = [f'# {title} · Source notes', intro,
                 'These links identify consulted texts, abstracts and catalogue records. '
                 'A source ID identifies a citation in the draft. A Thoth ID identifies a local edition when available. '
                 'A digest here applies to the cited resource, which may differ from the downloadable book.']
        for s in sources.values():
            lines += ['## Source ' + s['id'], f"[{s['title']}]({s['url']}) · {s['tradition']} · {s['language']}",
                      s['scope'], s['quality'], s['rights']]
            if s['catalog']:
                lines.append('Thoth ID ' + code(s['catalog']))
            if s.get('sha256'):
                lines.append('Text SHA-256 ' + code(s['sha256']))
            lines.append('\n'.join('- ' + link(t) for t in topics.values()
                                   if any(c['source'] == s['id'] for c in t['claims'])))
        yield bibliography, '\n\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--create', action='store_true', help='write missing reading copies without overwriting edits')
    args = parser.parse_args()
    output = ROOT / 'studies'
    if output.is_symlink():
        raise SystemExit('Expected a regular studies directory')
    for name, content in pages():
        file = output / name
        if args.create and not file.exists():
            with file.open('x', encoding='utf-8') as fh:
                fh.write(content)
        if file.is_symlink() or not file.is_file() or file.read_text(encoding='utf-8') != content:
            raise SystemExit(f'Check {name} against its public seed before replacing either copy.')
    print('Public seed reading copies match both validated source graphs.')
