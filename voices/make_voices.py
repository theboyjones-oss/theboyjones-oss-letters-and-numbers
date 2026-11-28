"""Turns voices/script.json into one .ogg clip per line in app/src/main/assets/voice/.
Uses ElevenLabs when ELEVENLABS_API_KEY is set and both voice ids are filled in config.json,
otherwise Piper (free neural voices that run on the GitHub build machine)."""
import json, os, subprocess, sys, tempfile, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'voice')
script = json.load(open(os.path.join(HERE, 'script.json')))
cfg = json.load(open(os.path.join(HERE, 'config.json')))
os.makedirs(OUT, exist_ok=True)

def to_ogg(src, dst, fmt=None):
    cmd = ['ffmpeg', '-loglevel', 'error', '-y']
    if fmt: cmd += ['-f', fmt]
    cmd += ['-i', src, '-af', 'silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,apad=pad_dur=0.08',
            '-ac', '1', '-c:a', 'libopus', '-b:a', '40k', dst]
    subprocess.run(cmd, check=True)

key = os.environ.get('ELEVENLABS_API_KEY', '').strip()
use_el = bool(key and all(cfg[w].get('elevenlabs_voice_id') for w in ('rex', 'nina')))
print('Provider:', 'ElevenLabs' if use_el else 'Piper')

if use_el:
    def make(item):
        cid, line = item
        vid = cfg[line['who']]['elevenlabs_voice_id']
        req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_64',
            data=json.dumps({'text': line['text'], 'model_id': 'eleven_multilingual_v2',
                             'voice_settings': {'stability': 0.45, 'similarity_boost': 0.8, 'style': 0.35}}).encode(),
            headers={'xi-api-key': key, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=120) as r, tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
            f.write(r.read()); tmp = f.name
        to_ogg(tmp, os.path.join(OUT, cid + '.ogg')); os.unlink(tmp)
    with ThreadPoolExecutor(4) as ex: list(ex.map(make, script.items()))
else:
    from piper import PiperVoice, SynthesisConfig
    models = os.path.join(ROOT, '.voice-models'); os.makedirs(models, exist_ok=True)
    voices = {}
    for who in ('rex', 'nina'):
        name = cfg[who]['piper']; lang, spk, q = name.split('-'); base = lang.split('_')[0]
        url = f'https://huggingface.co/rhasspy/piper-voices/resolve/main/{base}/{lang}/{spk}/{q}/{name}.onnx'
        for ext in ('', '.json'):
            p = os.path.join(models, name + '.onnx' + ext)
            if not os.path.exists(p): urllib.request.urlretrieve(url + ext, p)
        voices[who] = (PiperVoice.load(os.path.join(models, name + '.onnx')), SynthesisConfig(length_scale=cfg[who].get('length_scale', 1.0)))
    tmpdir = tempfile.mkdtemp()
    def synth(item):
        cid, line = item
        v, sc = voices[line['who']]
        wav = os.path.join(tmpdir, cid + '.wav')
        with wave.open(wav, 'wb') as w: v.synthesize_wav(line['text'], w, syn_config=sc)
        return wav, os.path.join(OUT, cid + '.ogg')
    jobs = [synth(i) for i in script.items()]
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex: list(ex.map(lambda j: to_ogg(*j), jobs))

json.dump(sorted(script), open(os.path.join(OUT, 'manifest.json'), 'w'))
json.dump(script, open(os.path.join(OUT, 'script.json'), 'w'), ensure_ascii=False)
print('Made', len(script), 'clips')
