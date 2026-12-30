"""Builds the playable pages from web/game.src.html:
  web/index.html                      browser version (Google Fonts)
  app/src/main/assets/index.html      Android version (bundled fonts)
Run after editing the game or voices/script.json:  python3 tools/build_game.py"""
import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, 'web/game.src.html')).read()
script = json.load(open(os.path.join(ROOT, 'voices/script.json')))
con = open(os.path.join(ROOT, 'web/conundrums.txt')).read().strip()
page = src.replace('__CON__', con).replace('__SCRIPT__', json.dumps(script, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
assert '__CON__' not in page and '__SCRIPT__' not in page
open(os.path.join(ROOT, 'web/index.html'), 'w').write(page)
fonts = ''.join(f"@font-face{{font-family:'{f}';src:url(fonts/{fn}.woff2) format('woff2');font-weight:{w};font-display:swap}}"
                for f, fn, w in [('Archivo Black', 'archivo-black', 400), ('Archivo', 'archivo-400', 400), ('Archivo', 'archivo-600', 600), ('Archivo', 'archivo-700', 700), ('Lexend', 'lexend-400', 400), ('Lexend', 'lexend-700', 700), ('Space Grotesk', 'spacegrotesk-500', 500), ('Space Grotesk', 'spacegrotesk-700', 700), ('Fraunces', 'fraunces-600', 600), ('Fraunces', 'fraunces-700', 700)])
fonts += "@font-face{font-family:'Fraunces';src:url(fonts/fraunces-600-italic.woff2) format('woff2');font-weight:600;font-style:italic;font-display:swap}"
app = re.sub(r'<link rel="preconnect"[^>]*>\n', '', page)
app = re.sub(r'<link href="https://fonts.googleapis.com[^>]*>', '<style>' + fonts + '</style>', app)
assert 'googleapis' not in app
app = app.replace('<script>\n{', '<script src="lib/supabase.js"></script>\n<script>\n{', 1)
assert 'lib/supabase.js' in app
open(os.path.join(ROOT, 'app/src/main/assets/index.html'), 'w').write(app)
print('built', len(page) // 1024, 'KB')
