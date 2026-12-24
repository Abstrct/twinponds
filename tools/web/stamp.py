#!/usr/bin/env python3
"""Mark the pages' links to the site's code with its version (site.css?v=1a2b3c4d), just before it goes online.

A browser keeps a file for ten minutes, so without this a visitor just after an update can get the new page with the
old styles. GitHub Actions runs it on its own copy of web/: the files in the repository stay plain.

    python3 tools/web/stamp.py [FOLDER]"""
import hashlib
import os
import re
import sys

WEB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'web')
files = sorted(os.path.join(d, f) for d, _, fs in os.walk(WEB) for f in fs)
h = hashlib.sha1()
for f in files:
    if f.endswith(('.css', '.js', '.wasm')):
        h.update(open(f, 'rb').read())
v = h.hexdigest()[:8]
n = 0
for f in files:
    if f.endswith('.html'):
        text, k = re.subn(r'((?:src|href)="(?!https?:)[^"?]+\.(?:css|js|wasm))"', r'\1?v=%s"' % v, open(f, encoding='utf-8').read())
        open(f, 'w', encoding='utf-8').write(text)
        n += k
print('version %s on %d links' % (v, n))
sys.exit(n == 0)
