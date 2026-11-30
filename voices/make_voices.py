"""Makes the presenters' voice clips from voices/script.json.

  python voices/make_voices.py rex  OUTDIR      every Rex line  -> OUTDIR/<id>.ogg   (settings: voices/rex.json)
  python voices/make_voices.py nina OUTDIR      every Nina line -> OUTDIR/<id>.ogg   (settings: voices/nina.json)
  python voices/make_voices.py merge DIR...     copies clips into app/src/main/assets/voice/ with manifest.json

Engines (the "engine" setting):
  supertonic  Supertonic 3, the AI voices BookTalk uses; "blend" mixes M1-M5 / F1-F5
  eleven      ElevenLabs recordings kept in voices/eleven/ (made by voices/eleven_voices.py)
  pocket      Kyutai Pocket TTS (sherpa-onnx), cloning a real voice from kyutai/tts-voices ("reference")
  piper       Piper neural voices ("piper": model name)
Every clip is trimmed, optionally pitch-shifted ("pitch"), loudness-levelled and saved as Opus."""
import glob, json, math, os, shutil, subprocess, sys, tarfile, tempfile, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODELS = os.path.join(ROOT, '.voice-models')
THREADS = int(os.environ.get('VOICE_THREADS', '2'))
script = json.load(open(os.path.join(HERE, 'script.json')))


def to_ogg(src, dst, pitch=1.0):
    """Light-touch clean-up that keeps the voice's natural rise and fall: trim silence, optional pitch shift,
    rumble filter, a touch of presence, then two-pass loudness levelling that only changes the overall
    volume (no compression), soft fades, 48 kHz Opus."""
    import soundfile as sf
    sr = sf.info(src).samplerate
    af = ['silenceremove=start_periods=1:start_threshold=-50dB', 'areverse', 'silenceremove=start_periods=1:start_threshold=-50dB', 'areverse']
    if abs(pitch - 1) > 0.001:
        af += [f'asetrate={int(sr * pitch)}', f'aresample={sr}', f'atempo={1 / pitch:.5f}']
    af += ['aresample=48000:resampler=soxr', 'highpass=f=70', 'equalizer=f=3000:t=q:w=1.4:g=1']
    pre = ','.join(af)
    # pass 1: measure loudness
    # (very short clips such as single letters are padded for the measurement only)
    m = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', src, '-af', pre + ',apad=pad_dur=1.5,loudnorm=I=-16:TP=-1.5:LRA=20:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    try:
        j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
        vals = [float(j[k]) for k in ('input_i', 'input_tp', 'input_lra', 'input_thresh', 'target_offset')]
        if not all(math.isfinite(v) for v in vals) or vals[0] < -98: raise ValueError('unmeasurable')
        ln = (f"loudnorm=I=-16:TP=-1.5:LRA=20:linear=true:measured_I={j['input_i']}:measured_TP={j['input_tp']}"
              f":measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}")
    except Exception:
        # fall back to a plain gain that brings the peak to -2 dB
        v = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', src, '-af', pre + ',volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
        try: peak = float(v.split('max_volume:')[1].split('dB')[0])
        except Exception: peak = -2.0
        ln = f'volume={-2.0 - peak:.2f}dB'
    full = pre + ',' + ln + ',aresample=48000,afade=t=in:d=0.012,apad=pad_dur=0.06'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-af', full, '-ac', '1', '-ar', '48000',
                    '-c:a', 'libopus', '-b:a', '64k', '-application', 'audio', dst], check=True)
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', dst], capture_output=True, text=True).stdout or 0)
    if d > 0.2:
        tmp = dst + '.tmp.ogg'
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', dst, '-af', f'afade=t=out:st={d - 0.06:.3f}:d=0.06', '-c:a', 'libopus', '-b:a', '64k', tmp], check=True)
        os.replace(tmp, dst)


def supertonic(lines, cfg, tmp):
    import numpy as np, onnxruntime as ort, soundfile as sf
    from huggingface_hub import snapshot_download
    sys.path.insert(0, HERE)
    from supertonic_helper import TextToSpeech, load_cfgs, load_text_processor, load_voice_style, Style
    st = os.path.join(MODELS, 'supertonic-3')
    snapshot_download('supertone-oss-archive/supertonic-3', revision='aafc6e32416a594460b32413efc49d7fe4ce6d46', local_dir=st)
    onnx = os.path.join(st, 'onnx')
    o = ort.SessionOptions(); o.intra_op_num_threads = THREADS; o.inter_op_num_threads = 1
    o.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess = lambda n: ort.InferenceSession(os.path.join(onnx, n), sess_options=o, providers=['CPUExecutionProvider'])
    tts = TextToSpeech(load_cfgs(onnx), load_text_processor(onnx), sess('duration_predictor.onnx'), sess('text_encoder.onnx'), sess('vector_estimator.onnx'), sess('vocoder.onnx'))
    tot = float(sum(cfg['blend'].values())); ttl = dp = 0
    for name, w in cfg['blend'].items():
        s = load_voice_style([os.path.join(st, 'voice_styles', name + '.json')])
        ttl = ttl + s.ttl * (w / tot); dp = dp + s.dp * (w / tot)
    style = Style(ttl, dp)
    for i, (cid, text) in enumerate(lines):
        np.random.seed(1000 + i)
        wav, _ = tts(text, 'en', style, cfg.get('steps', 10), speed=cfg.get('speed', 1.0), silence_duration=0.1)
        sf.write(os.path.join(tmp, cid + '.wav'), wav[0], tts.sample_rate)
        if i % 100 == 0: print('supertonic', i, '/', len(lines), flush=True)


def pocket(lines, cfg, tmp):
    import numpy as np, soundfile as sf, sherpa_onnx as so
    d = os.path.join(MODELS, 'pocket-tts')
    if not os.path.exists(os.path.join(d, 'lm_main.int8.onnx')):
        os.makedirs(d, exist_ok=True)
        tb = os.path.join(MODELS, 'pocket.tar.bz2')
        urllib.request.urlretrieve('https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/sherpa-onnx-pocket-tts-int8-2026-01-26.tar.bz2', tb)
        with tarfile.open(tb) as t:
            for m in t.getmembers():
                if m.isfile():
                    m.name = os.path.basename(m.name); t.extract(m, d)
    p = so.OfflineTtsPocketModelConfig(lm_flow=f'{d}/lm_flow.int8.onnx', lm_main=f'{d}/lm_main.int8.onnx', encoder=f'{d}/encoder.onnx',
                                       decoder=f'{d}/decoder.int8.onnx', text_conditioner=f'{d}/text_conditioner.onnx',
                                       vocab_json=f'{d}/vocab.json', token_scores_json=f'{d}/token_scores.json')
    tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(pocket=p, num_threads=THREADS)))
    ref_src = os.path.join(MODELS, os.path.basename(cfg['reference']))
    if not os.path.exists(ref_src):
        urllib.request.urlretrieve('https://huggingface.co/kyutai/tts-voices/resolve/main/' + cfg['reference'], ref_src)
    ref_wav = os.path.join(tmp, '_reference.wav')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', ref_src, '-t', '25', '-ac', '1', '-ar', '24000', ref_wav], check=True)
    ref, sr = sf.read(ref_wav, dtype='float32')
    gc = so.GenerationConfig()
    gc.reference_audio = ref.tolist(); gc.reference_sample_rate = sr
    gc.num_steps = cfg.get('steps', 5); gc.speed = cfg.get('speed', 1.0)
    gc.extra = {'temperature': str(cfg.get('temperature', 0.7))}
    retried = 0
    for i, (cid, text) in enumerate(lines):
        # Pocket TTS occasionally keeps talking after the line ends; remake any clip far longer than the words need
        limit = (0.5 * len(text.split()) + 0.8) * 1.8 / gc.speed + 1.0
        best = None
        for attempt in range(5):
            if attempt:
                gc.extra = {'temperature': str(max(0.3, float(cfg.get('temperature', 0.7)) - 0.1 * attempt))}
            a = tts.generate(text, gc)
            dur = len(a.samples) / a.sample_rate
            if best is None or dur < best[1]: best = (a, dur)
            if dur <= limit: break
            retried += 1
        gc.extra = {'temperature': str(cfg.get('temperature', 0.7))}
        a, dur = best
        samples = np.array(a.samples, dtype='float32')
        if dur > limit:   # still rambling after 5 tries: keep only the expected length, faded out
            n = int(limit * a.sample_rate); samples = samples[:n]; f = min(n, int(0.25 * a.sample_rate)); samples[-f:] *= np.linspace(1, 0, f)
            print('trimmed', cid, round(dur, 1), 's', flush=True)
        sf.write(os.path.join(tmp, cid + '.wav'), samples, a.sample_rate)
        if i % 100 == 0: print('pocket', i, '/', len(lines), flush=True)
    print('pocket remade', retried, 'over-long takes', flush=True)


def piper(lines, cfg, tmp):
    from piper import PiperVoice, SynthesisConfig
    os.makedirs(MODELS, exist_ok=True)
    name = cfg['piper']; lang, spk, q = name.split('-')
    url = f'https://huggingface.co/rhasspy/piper-voices/resolve/main/{lang.split("_")[0]}/{lang}/{spk}/{q}/{name}.onnx'
    for ext in ('', '.json'):
        p = os.path.join(MODELS, name + '.onnx' + ext)
        if not os.path.exists(p): urllib.request.urlretrieve(url + ext, p)
    v = PiperVoice.load(os.path.join(MODELS, name + '.onnx')); sc = SynthesisConfig(length_scale=1 / cfg.get('speed', 1.0))
    for cid, text in lines:
        with wave.open(os.path.join(tmp, cid + '.wav'), 'wb') as w: v.synthesize_wav(text, w, syn_config=sc)


def eleven(lines, cfg, tmp):
    import eleven_voices as ev
    for cid, _ in lines:
        src = ev.clip_path(cid)
        if not os.path.exists(src):
            sys.exit(f'missing ElevenLabs recording for {cid}: run voices/eleven_voices.py first')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-ac', '1', os.path.join(tmp, cid + '.wav')], check=True)


def make(who, out):
    cfg = json.load(open(os.path.join(HERE, who + '.json')))
    lines = [(cid, l['text']) for cid, l in script.items() if l['who'] == who]
    part = os.environ.get('VOICE_PART')          # e.g. "1/2": make every other line, for running in parallel
    if part:
        k, n = map(int, part.split('/')); lines = lines[k - 1::n]
    print(who, 'engine', cfg['engine'], '-', len(lines), 'lines', flush=True)
    os.makedirs(out, exist_ok=True); tmp = tempfile.mkdtemp()
    {'supertonic': supertonic, 'pocket': pocket, 'piper': piper, 'eleven': eleven}[cfg['engine']](lines, cfg, tmp)
    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(lambda c: to_ogg(os.path.join(tmp, c[0] + '.wav'), os.path.join(out, c[0] + '.ogg'), cfg.get('pitch', 1.0)), lines))
    print(who, 'made', len(lines), 'clips', flush=True)


def merge(dirs):
    dst = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'voice')
    shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
    for d in dirs:
        for f in glob.glob(os.path.join(d, '*.ogg')): shutil.copy(f, dst)
        if os.path.exists(os.path.join(d, 'pack.json')): shutil.copy(os.path.join(d, 'pack.json'), dst)
    if not os.path.exists(os.path.join(dst, 'pack.json')) and all(json.load(open(os.path.join(HERE, w + '.json')))['engine'] == 'eleven' for w in ('rex', 'nina')):
        json.dump({'studio': True}, open(os.path.join(dst, 'pack.json'), 'w'))   # every voice is built in: phones record nothing
    have = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(dst, '*.ogg')))
    json.dump(have, open(os.path.join(dst, 'manifest.json'), 'w'))
    missing = [c for c in script if c not in have]
    print('merged', len(have), 'clips; missing', len(missing), missing[:10])


if __name__ == '__main__':
    if sys.argv[1] == 'merge': merge(sys.argv[2:])
    else: make(sys.argv[1], sys.argv[2])
