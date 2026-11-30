"""Makes the studio audience sounds and theme music listed in voices/sfx.json with ElevenLabs, once each.
Kept in voices/eleven/sfx/<name>-<hash>.mp3 so later builds reuse them; nothing is remade unless its prompt changes.
  python voices/eleven_sfx.py                 make anything missing (needs ELEVENLABS_API_KEY)
  python voices/eleven_sfx.py convert OUTDIR  write OUTDIR/sfx_<name>.ogg for the app"""
import glob, hashlib, json, os, subprocess, sys, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, 'eleven', 'sfx')
SPEC = {k: v for k, v in json.load(open(os.path.join(HERE, 'sfx.json'))).items() if not k.startswith('_')}
API = 'https://api.elevenlabs.io'


def path(name):
    v = SPEC[name]
    h = hashlib.sha1(json.dumps([v['type'], v['seconds'], v['prompt']]).encode()).hexdigest()[:12]
    return os.path.join(STORE, f'{name}-{h}.mp3')


def post(url, key, body):
    r = urllib.request.Request(API + url, data=json.dumps(body).encode(), headers={'xi-api-key': key, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=300) as resp:
        return resp.read()


def make():
    todo = [n for n in SPEC if not os.path.exists(path(n))]
    print(len(todo), 'sounds to make:', todo, flush=True)
    if not todo:
        return
    key = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if not key:
        print('no ELEVENLABS_API_KEY: skipping'); return
    sub = json.loads(urllib.request.urlopen(urllib.request.Request(API + '/v1/user/subscription', headers={'xi-api-key': key})).read())
    left = sub['character_limit'] - sub['character_count']
    print('credits left:', left, flush=True)
    if left < 4000:
        print('Keeping a safety margin of credits: not making sounds now.'); return
    os.makedirs(STORE, exist_ok=True)
    for n in todo:
        v = SPEC[n]
        try:
            if v['type'] == 'music':
                audio = post('/v1/music?output_format=mp3_44100_128', key, {'prompt': v['prompt'], 'music_length_ms': int(v['seconds'] * 1000), 'force_instrumental': True})
            else:
                audio = post('/v1/sound-generation?output_format=mp3_44100_128', key, {'text': v['prompt'], 'duration_seconds': v['seconds'], 'prompt_influence': 0.5})
            if len(audio) < 2000:
                raise ValueError('empty audio')
            open(path(n), 'wb').write(audio)
            print('made', n, len(audio), 'bytes', flush=True)
        except urllib.error.HTTPError as e:
            print('could not make', n, e.code, e.read()[:300], flush=True)
        except Exception as e:
            print('could not make', n, e, flush=True)
    sub = json.loads(urllib.request.urlopen(urllib.request.Request(API + '/v1/user/subscription', headers={'xi-api-key': key})).read())
    print('credits now used:', sub['character_count'], 'of', sub['character_limit'], flush=True)


def convert(out):
    os.makedirs(out, exist_ok=True)
    for n in SPEC:
        src = path(n)
        if not os.path.exists(src):
            continue
        music = SPEC[n]['type'] == 'music'
        af = 'loudnorm=I=-20:TP=-2:LRA=11' if music else 'loudnorm=I=-24:TP=-3:LRA=11'
        af += ',afade=t=in:d=0.05'
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-af', af, '-ar', '48000', '-ac', '2' if music else '1',
                        '-c:a', 'libopus', '-b:a', '96k' if music else '64k', os.path.join(out, f'sfx_{n}.ogg')], check=True)
        print('converted', n)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'convert':
        convert(sys.argv[2])
    else:
        make()
