"""Turns voices/script.json into one .ogg clip per line in app/src/main/assets/voice/.
The engine is set in voices/config.json: supertonic (default; the same AI voices and blending as BookTalk),
piper, or elevenlabs (needs the ELEVENLABS_API_KEY repo secret and voice ids)."""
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
engine = cfg.get('engine', 'supertonic')
if engine == 'elevenlabs' and not (key and all(cfg[w].get('elevenlabs_voice_id') for w in ('rex', 'nina'))):
    print('ElevenLabs needs ELEVENLABS_API_KEY and both voice ids; using Supertonic instead'); engine = 'supertonic'
print('Engine:', engine)
tmpdir = tempfile.mkdtemp()

if engine == 'elevenlabs':
    def make(item):
        cid, line = item
        vid = cfg[line['who']]['elevenlabs_voice_id']
        req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_64',
            data=json.dumps({'text': line['text'], 'model_id': 'eleven_multilingual_v2',
                             'voice_settings': {'stability': 0.45, 'similarity_boost': 0.8, 'style': 0.35}}).encode(),
            headers={'xi-api-key': key, 'Content-Type': 'application/json'})
        tmp = os.path.join(tmpdir, cid + '.mp3')
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, 'wb') as f: f.write(r.read())
        to_ogg(tmp, os.path.join(OUT, cid + '.ogg'))
    with ThreadPoolExecutor(4) as ex: list(ex.map(make, script.items()))

elif engine == 'supertonic':
    import glob
    import numpy as np, onnxruntime as ort, soundfile as sf
    from huggingface_hub import snapshot_download
    sys.path.insert(0, HERE)
    from supertonic_helper import TextToSpeech, load_cfgs, load_text_processor, load_voice_style, Style
    st = os.path.join(ROOT, '.voice-models', 'supertonic-3')
    snapshot_download('supertone-oss-archive/supertonic-3', revision='aafc6e32416a594460b32413efc49d7fe4ce6d46', local_dir=st)
    onnx = os.path.join(st, 'onnx')
    o = ort.SessionOptions(); o.intra_op_num_threads = os.cpu_count() or 2; o.inter_op_num_threads = 1
    o.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess = lambda n: ort.InferenceSession(os.path.join(onnx, n), sess_options=o, providers=['CPUExecutionProvider'])
    tts = TextToSpeech(load_cfgs(onnx), load_text_processor(onnx), sess('duration_predictor.onnx'), sess('text_encoder.onnx'), sess('vector_estimator.onnx'), sess('vocoder.onnx'))
    def blend(weights):
        tot = float(sum(weights.values())); ttl = dp = 0
        for name, w in weights.items():
            s = load_voice_style([os.path.join(st, 'voice_styles', name + '.json')])
            ttl = ttl + s.ttl * (w / tot); dp = dp + s.dp * (w / tot)
        return Style(ttl, dp)
    styles = {w: blend(cfg[w]['blend']) for w in ('rex', 'nina')}
    print('voices available:', sorted(os.path.basename(v)[:-5] for v in glob.glob(os.path.join(st, 'voice_styles', '*.json'))))
    jobs = []
    for i, (cid, line) in enumerate(script.items()):
        c = cfg[line['who']]; np.random.seed(1000 + i)
        wav, _ = tts(line['text'], 'en', styles[line['who']], c.get('steps', 10), speed=c.get('speed', 1.0), silence_duration=0.1)
        p = os.path.join(tmpdir, cid + '.wav'); sf.write(p, wav[0], tts.sample_rate); jobs.append((p, os.path.join(OUT, cid + '.ogg')))
        if i % 100 == 0: print(i, cid, flush=True)
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex: list(ex.map(lambda j: to_ogg(*j), jobs))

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
        voices[who] = (PiperVoice.load(os.path.join(models, name + '.onnx')), SynthesisConfig(length_scale=1 / cfg[who].get('speed', 1.0)))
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
