"""Apply a strictly typed display overlay to a freshly generated install page."""
import html, json, re, sys
from pathlib import Path

CARD = re.compile(r'  <section class="card" id="([\w.-]+)" data-app="\1">.*?  </section>\n', re.S)
DEFAULT = dict(title='테스트 빌드', notice='', install='설치', accent='', order=[], names={}, notes={})


def check(condition, message):
    if not condition:
        raise ValueError(message)


def label(value, length, empty=False):
    check(isinstance(value, str) and len(value) <= length and value.isprintable()
          and (empty or value.strip()) and not re.search(r'[<>]|https?[:/]|xox[baprs]-|sk-|Bearer |-----BEGIN|@', value, re.I),
          'Use short public text without markup, addresses or credentials.')
    return html.escape(value)


def render(page, config, editing=False):
    check(isinstance(config, dict) and config.keys() <= DEFAULT.keys(), 'Unknown field')
    opts = {**DEFAULT, **config}
    matches = list(CARD.finditer(page))
    cards = {m[1]: m[0] for m in matches}
    check(cards and len(cards) == len(matches) == page.count('<section ') and
          ''.join(cards.values()) == page[matches[0].start():matches[-1].end()], 'Unexpected card layout')
    order = opts['order']
    check(isinstance(order, list) and all(isinstance(b, str) for b in order)
          and len(set(order)) == len(order), 'Invalid order')
    for key in ('names', 'notes'):
        check(isinstance(opts[key], dict), 'Expected bundle map')
        if editing:
            check(opts[key].keys() <= cards.keys(), 'Unknown app')
    if editing:
        check(set(order) <= cards.keys(), 'Unknown app in order')
    title = label(opts['title'], 48)
    notice = label(opts['notice'], 140, True)
    install = label(opts['install'], 12)
    accent = opts['accent']
    check(isinstance(accent, str) and (not accent or re.fullmatch('#[a-fA-F0-9]{6}', accent)), 'Invalid accent')
    for b, card in cards.items():
        if b in opts['names']:
            name = label(opts['names'][b], 48)
            card = re.sub('<h2>.*?</h2>', lambda m: '<h2>'+name+'</h2>', card, count=1)
        if b in opts['notes']:
            note = label(opts['notes'][b], 100)
            card = card.replace('    <div class="row">', f'    <p>{note}</p>\n    <div class="row">')
        cards[b] = card.replace('</svg> 설치</a>', '</svg> '+install+'</a>').replace(' 설치" href=', ' '+install+'" href=')
    body = ''.join(cards[b] for b in dict.fromkeys(order+list(cards)) if b in cards)
    page = page[:matches[0].start()] + body + page[matches[-1].end():]
    check(page.count('테스트 빌드') >= 2, 'Unexpected template')
    page = page.replace('테스트 빌드', title, 2)
    if notice:
        page = page.replace('</h1>', '</h1>\n  <p>'+notice+'</p>', 1)
    if accent:
        page = page.replace('</style>', '  :root { --accent: '+accent+'; }\n</style>', 1)
    return page.replace('</head>', '<meta name="page-editor" content="1">\n</head>', 1)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    index = root/'index.html'
    index.write_text(render(index.read_text(), json.loads((root/'page.json').read_text())))
