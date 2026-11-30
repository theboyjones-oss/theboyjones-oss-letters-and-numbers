"""Builds words.json for the game from the English Speller Database (SCOWL), British spellings (-ise and -ize).
   SCOWL_PRE=path/to/data/scowl-pre.txt python tools/wordlist/make_words.py
Output: {"words": [...], "level": "123..."}  one digit per word:
   1 = everyday (size 60 or less): the computer opponents use these
   2 = valid, less common (up to size 80)
   3 = rare or old-fashioned but valid (size 85): accepted, but not shown as 'best possible' unless nothing else is
Words from the previous list that SCOWL lacks are kept as level 2 (if they contain a vowel)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scowl_parse
d = scowl_parse.parse(85)
old_path = os.environ.get('OLD_WORDS')
if old_path:
    for w in json.load(open(old_path)):
        if w not in d and re.search('[aeiouy]', w) and 2 <= len(w) <= 9: d[w] = 80
words = sorted(d)
lvl = ''.join('1' if d[w] <= 60 else '2' if d[w] <= 80 else '3' for w in words)
out = {'words': words, 'level': lvl, 'source': 'English Speller Database (SCOWL), Copyright 2000-2026 Kevin Atkinson'}
for p in ['app/src/main/assets/words.json', 'web/words.json']:
    json.dump(out, open(p, 'w'), separators=(',', ':'))
print(len(words), 'words;', lvl.count('1'), 'everyday,', lvl.count('2'), 'less common,', lvl.count('3'), 'rare')
