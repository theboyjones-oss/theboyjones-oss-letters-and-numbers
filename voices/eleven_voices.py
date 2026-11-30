"""Makes ElevenLabs recordings for every line whose presenter uses "engine": "eleven" (voices/<who>.json).

Recordings are kept in voices/eleven/<hash>.mp3, where the hash covers the voice, model, settings and exact
wording, so each line is paid for once: later builds reuse them and only new or reworded lines are made.
  python voices/eleven_voices.py            (needs ELEVENLABS_API_KEY)
Stops before spending anything if the account hasn't enough credits left for the missing lines."""
import hashlib, json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, 'eleven')
script = json.load(open(os.path.join(HERE, 'script.json')))
API = 'https://api.elevenlabs.io'


def cfg_for(who):
    c = json.load(open(os.path.join(HERE, who + '.json')))
    return c if c.get('engine') == 'eleven' else None


def body_for(text, c):
    b = {'text': text, 'model_id': c['model']}
    if c.get('settings'):
        b['voice_settings'] = c['settings']
    return b


def clip_name(text, c):
    key = json.dumps([c['voice'], body_for(text, c), c.get('format', 'mp3_44100_128')], sort_keys=True)
    return hashlib.sha1(key.encode()).hexdigest()[:20] + '.mp3'


def clip_path(cid):
    """Where the recording of line cid lives (None if that presenter doesn't use ElevenLabs)."""
    c = cfg_for(script[cid]['who'])
    return os.path.join(STORE, clip_name(script[cid]['text'], c)) if c else None


def req(path, key, data=None):
    r = urllib.request.Request(API + path, data=json.dumps(data).encode() if data is not None else None,
                               headers={'xi-api-key': key, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=120) as resp:
        return resp.read()


IDS = {}


def voice_id(c, key):
    """c['voice'] is either a voice ID or the start of a voice's name in the account's voice list."""
    v = c['voice']
    if v not in IDS:
        voices = json.loads(req('/v1/voices', key))['voices']
        hit = [x['voice_id'] for x in voices if x['voice_id'] == v or x['name'].lower().startswith(v.lower())]
        if not hit:
            sys.exit(f'Voice "{v}" is not in the ElevenLabs account')
        IDS[v] = hit[0]
        print('voice', v, '->', hit[0], flush=True)
    return IDS[v]


def main():
    key = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    todo = []
    for cid, l in script.items():
        c = cfg_for(l['who'])
        if c and not os.path.exists(os.path.join(STORE, clip_name(l['text'], c))):
            todo.append((cid, l['text'], c))
    chars = sum(len(t) for _, t, _ in todo)
    # credits per character: about 0.37 was measured for Eleven v4; allow a margin
    need = int(sum(len(t) * (0.5 if 'v4' in c['model'] else 1.0) for _, t, c in todo))
    print(len(todo), 'lines to record,', chars, 'characters, up to about', need, 'credits', flush=True)
    if not todo:
        return
    if not key:
        sys.exit('ELEVENLABS_API_KEY is not set, so the missing lines cannot be made')
    sub = json.loads(req('/v1/user/subscription', key))
    left = sub['character_limit'] - sub['character_count']
    print('credits left:', left, 'of', sub['character_limit'], flush=True)
    if need > left:
        sys.exit(f'Not enough ElevenLabs credits: need about {need}, have {left}. Nothing was made.')
    os.makedirs(STORE, exist_ok=True)
    for _, _, c in todo:
        voice_id(c, key)

    def one(item):
        cid, text, c = item
        dst = os.path.join(STORE, clip_name(text, c))
        for attempt in range(6):
            try:
                audio = req(f"/v1/text-to-speech/{IDS[c['voice']]}?output_format={c.get('format', 'mp3_44100_128')}", key, body_for(text, c))
                if len(audio) < 500:
                    raise ValueError('empty audio')
                open(dst + '.part', 'wb').write(audio); os.replace(dst + '.part', dst)
                return True
            except urllib.error.HTTPError as e:
                msg = e.read()[:200]
                if e.code in (401, 402, 403):
                    print('stopped:', cid, e.code, msg, flush=True); return False
                print('retry', cid, e.code, msg, flush=True)
            except Exception as e:
                print('retry', cid, e, flush=True)
            time.sleep(2 + attempt * 3)
        return False

    done = 0
    with ThreadPoolExecutor(int(os.environ.get('ELEVEN_THREADS', '3'))) as ex:
        for ok in ex.map(one, todo):
            done += ok
            if done % 100 == 0 and ok:
                print('made', done, 'of', len(todo), flush=True)
    sub = json.loads(req('/v1/user/subscription', key))
    print('made', done, 'of', len(todo), '- credits now used:', sub['character_count'], 'of', sub['character_limit'], flush=True)
    if done < len(todo):
        sys.exit(f'{len(todo) - done} lines could not be made')


if __name__ == '__main__':
    main()
