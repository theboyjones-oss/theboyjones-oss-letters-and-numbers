"""Records the same few Nina lines in several Kyutai voices so they can be compared.
Writes auditions/<speaker>.mp3 and auditions/list.txt (every voice file in kyutai/tts-voices/vctk)."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_voices as mv
from huggingface_hub import list_repo_files

files = sorted(f for f in list_repo_files('kyutai/tts-voices') if f.endswith('.wav'))
os.makedirs('auditions', exist_ok=True)
open('auditions/list.txt', 'w').write('\n'.join(files))
# British women in the VCTK corpus, clean ("enhanced") recordings only
WANT = ['p236', 'p228', 'p229', 'p240', 'p244', 'p250', 'p257', 'p276']
refs = {sp: f'vctk/{sp}_023_enhanced.wav' for sp in WANT if f'vctk/{sp}_023_enhanced.wav' in files}
print('candidates:', refs)
# settings tuned for naturalness: no pitch shift, near-normal pace, more generation steps
base = dict(json.load(open(os.path.join(mv.HERE, 'nina.json'))), pitch=1.0, speed=0.97, steps=8, temperature=0.6)
lines = [('a', "Thank you, Rex. Now then. How many big ones would you like?"), ('b', "Nine hundred and fifty-two."),
         ('c', "Exactly right. Very nice working."), ('d', "That's the numbers. Rex?")]
for sp, ref in refs.items():
    cfg = dict(base, reference=ref)
    tmp = tempfile.mkdtemp()
    mv.pocket(lines, cfg, tmp)
    oggs = []
    for cid, _ in lines:
        o = os.path.join(tmp, cid + '.ogg'); mv.to_ogg(os.path.join(tmp, cid + '.wav'), o, cfg.get('pitch', 1.0)); oggs.append(o)
    lst = os.path.join(tmp, 'l.txt'); open(lst, 'w').write(''.join(f"file '{o}'\n" for o in oggs))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-af', 'apad=pad_dur=0.4', '-c:a', 'libmp3lame', '-b:a', '96k', f'auditions/nina-{sp}.mp3'], check=True)
    print('made', sp, flush=True)
