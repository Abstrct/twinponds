"""Build playtests/friends/listen.html: the blind listening quiz, with every tune inside the one file.

    python3 tools/listen_page.py

Run it again whenever soundtrack/ changes. Needs macOS (afconvert).
"""
import base64
import glob
import json
import os
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tunes = sorted(glob.glob(os.path.join(ROOT, 'soundtrack', '*.m4a')))
assert len(tunes) == 12, tunes
page = open(os.path.join(ROOT, 'tools', 'listen_page.html')).read()
data = []
with tempfile.TemporaryDirectory() as d:
    for f in tunes:
        assert os.path.basename(f)[:-4] in page, f
        o = os.path.join(d, 'a.m4a')
        subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '96000', f, o], check=True)
        data.append(base64.b64encode(open(o, 'rb').read()).decode())
assert page.count('/*AUDIO*/[]') == 1
out = os.path.join(ROOT, 'playtests', 'friends', 'listen.html')
open(out, 'w').write(page.replace('/*AUDIO*/[]', json.dumps(data)))
print('wrote playtests/friends/listen.html (%.1f MB)' % (os.path.getsize(out) / 1e6))
