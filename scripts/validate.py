from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import re

root = Path(__file__).resolve().parents[1]
errors = []
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.paragraphs = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a: self.ids.add(a['id'])
        if tag == 'a' and 'href' in a: self.links.append(a['href'])
        if tag == 'img' and 'src' in a: self.links.append(a['src'])
        if tag == 'p': self.paragraphs += 1

pages = {}
for path in root.rglob('*.html'):
    raw = path.read_text(encoding='utf-8')
    expected = 'https://tmarsee530.github.io/reformed-ledger-site/' + (str(path.parent.relative_to(root)) + '/' if path.parent != root else '')
    for pattern in [r'<link rel="canonical" href="([^"]+)"', r'<meta property="og:url" content="([^"]+)"']:
        match = re.search(pattern, raw)
        if not match or match.group(1) != expected:
            errors.append(f'{path}: missing or incorrect canonical/social URL')
    parser = Page()
    parser.feed(raw)
    pages[path.resolve()] = parser
    if path.parent.parent == root / 'articles':
        if parser.paragraphs < 5: errors.append(f'{path}: incomplete essay')
        if not any(marker in raw.lower() for marker in ['approved for publication', 'published under the temporary ai editorial policy']): errors.append(f'{path}: missing approval disclosure')
        if re.search(r'Editorial review: verify|awaiting human editorial approval|not approved for publication', raw, re.I):
            errors.append(f'{path}: unpublished editorial material')
for path, page in pages.items():
    for link in page.links:
        u = urlsplit(link)
        if u.scheme or u.netloc: continue
        target = (path.parent / unquote(u.path)).resolve() if u.path else path
        if target.is_dir(): target = target / 'index.html'
        if not target.is_relative_to(root) or not target.exists():
            errors.append(f'{path}: broken link {link}')
        elif u.fragment and target in pages and unquote(u.fragment) not in pages[target].ids:
            errors.append(f'{path}: missing anchor {link}')
for required in ['index.html', 'articles/index.html']:
    if not (root / required).exists(): errors.append(f'Missing {required}')
if errors: raise SystemExit('\n'.join(errors))
print(f'Validated {len(pages)} HTML pages')
