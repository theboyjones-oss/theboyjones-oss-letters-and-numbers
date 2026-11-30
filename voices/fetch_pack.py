"""Downloads the presenter recordings Gareth's phone uploaded (Supabase storage, bucket "voicepack"),
cleans each one up like the other clips and writes OUTDIR/<id>.ogg plus OUTDIR/pack.json.
  python voices/fetch_pack.py manifest.json OUTDIR"""
import json, os, sys, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_voices as mv

BASE = 'https://rowwyhltcoaiwyyanxjm.supabase.co/storage/v1/object/public/voicepack/'
man, out = sys.argv[1], sys.argv[2]
m = json.load(open(man))
os.makedirs(out, exist_ok=True)
tmp = tempfile.mkdtemp()
known = set(mv.script)
# presenters taken from the phone recordings (none once Rex uses ElevenLabs)
ONLY = {'rex'} if json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rex.json')))['engine'] != 'eleven' else set()
# only recordings whose wording still matches the script (packs from before text tracking use the saved snapshot)
# trust the wording list only when the phone wrote it from what each recording actually says (textsVerified);
# older uploads use the snapshot of the script they were recorded from
texts = m.get('texts') if m.get('textsVerified') else json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pack_legacy_texts.json')))
ids = [i for i in m.get('ids', []) if i in known and mv.script[i]['who'] in ONLY and texts.get(i) == mv.script[i]['text']]
print(len(ids), 'recordings still match the script')

def one(cid):
    src = os.path.join(tmp, cid + '.wav')
    for attempt in range(3):
        try:
            urllib.request.urlretrieve(BASE + cid + '.wav', src); break
        except Exception:
            if attempt == 2: return False
    mv.to_ogg(src, os.path.join(out, cid + '.ogg'), 1.0)
    return True

with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
    ok = sum(ex.map(one, ids))
json.dump({'pack': m.get('pack'), 'voices': m.get('voices'), 'count': ok, 'studio': not ONLY}, open(os.path.join(out, 'pack.json'), 'w'))
print('voice pack', m.get('pack'), ':', ok, 'of', len(ids), 'recordings added')
