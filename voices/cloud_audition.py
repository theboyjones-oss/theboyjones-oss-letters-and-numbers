"""Audition Rex and Nina in ElevenLabs and/or Gemini voices (whichever API key is set).
Writes auditions/<who>-<service>-<voice>.mp3 plus auditions/info.txt. Uses only a few thousand credits."""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error

OUT = 'auditions'
os.makedirs(OUT, exist_ok=True)
INFO = []

REX = ["Well, welcome, welcome, welcome! It's Letters and Numbers. I'm Rex, Nina's here, and the clock's itching to get going.",
       "Ooh, now that's a good one. Nine letters! Absolutely magnificent.",
       "Right then, it's time for the numbers. Nina, over to you."]
NINA = ["Thank you, Rex. Now then. How many big ones would you like?",
        "And your target is... nine hundred and fifty-two.",
        "Exactly right. Very nice working. That's the numbers, Rex."]


def log(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    INFO.append(s)


def http(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 headers=dict({'Content-Type': 'application/json'}, **(headers or {})), method=method)
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def to_mp3(src, dst, raw_pcm=False):
    args = ['ffmpeg', '-loglevel', 'error', '-y']
    if raw_pcm:
        args += ['-f', 's16le', '-ar', '24000', '-ac', '1']
    subprocess.run(args + ['-i', src, '-af', 'loudnorm=I=-16:LRA=11', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k', dst], check=True)


def slug(s):
    return ''.join(c.lower() if c.isalnum() else '-' for c in s).strip('-')[:30]


# ---------------- ElevenLabs ----------------
def eleven(key):
    H = {'xi-api-key': key}
    def used():
        try:
            s = json.loads(http('https://api.elevenlabs.io/v1/user/subscription', headers=H))
            return f"{s.get('character_count')} of {s.get('character_limit')} credits used (tier {s.get('tier')})"
        except Exception as e:
            return f'credit check failed: {e} {getattr(e, "read", lambda: b"")()[:300]}'
    log('ElevenLabs:', used())
    try:
        models = json.loads(http('https://api.elevenlabs.io/v1/models', headers=H))
        ids = [m['model_id'] for m in models if m.get('can_do_text_to_speech')]
    except urllib.error.HTTPError as e:
        log('model list refused:', e.code, e.read()[:300]); ids = ['eleven_multilingual_v2']
    log('TTS models available:', ', '.join(ids))
    pick = [i for i in ids if 'v4' in i] + [i for i in ids if i == 'eleven_v3'] + [i for i in ids if i == 'eleven_multilingual_v2']
    model = pick[0] if pick else ids[0]
    log('using model', model)

    try:
        voices = json.loads(http('https://api.elevenlabs.io/v1/voices', headers=H))['voices']
    except urllib.error.HTTPError as e:
        log('voice list refused:', e.code, e.read()[:300])
        # well-known British premade voices
        voices = [{'voice_id': i, 'name': n, 'labels': {'accent': 'british', 'gender': g}} for i, n, g in [
            ('JBFqnCBsd6RMkjVDRZzb', 'George', 'male'), ('onwK4e9ZLuTAKqWW03F9', 'Daniel', 'male'),
            ('pFZP5JQG7iQjIQuC4Bku', 'Lily', 'female'), ('Xb7hH8MSUJpSbSDYk0k2', 'Alice', 'female')]]
    cand = {'rex': [], 'nina': []}
    for v in voices:
        lab = {k: str(x).lower() for k, x in (v.get('labels') or {}).items()}
        if 'brit' not in lab.get('accent', '') and 'english' not in lab.get('accent', ''):
            continue
        who = 'rex' if lab.get('gender') == 'male' else 'nina' if lab.get('gender') == 'female' else None
        if who:
            cand[who].append((v['voice_id'], v['name'], lab))
    # a few popular British voices from the shared library too
    for who, g in (('rex', 'male'), ('nina', 'female')):
        try:
            r = json.loads(http(f'https://api.elevenlabs.io/v1/shared-voices?page_size=12&gender={g}&accent=british&language=en&sort=trending', headers=H))
            added = 0
            for v in r.get('voices', []):
                if added >= 3 or any(c[1] == v['name'] for c in cand[who]):
                    continue
                uc = (v.get('use_case') or '') + ' ' + (v.get('descriptive') or '')
                if who == 'rex' and not any(w in uc for w in ('narrat', 'informative', 'entertain', 'confident', 'deep', 'professional')):
                    continue
                try:
                    res = json.loads(http(f"https://api.elevenlabs.io/v1/voices/add/{v['public_owner_id']}/{v['voice_id']}", {'new_name': v['name']}, H))
                    cand[who].append((res.get('voice_id', v['voice_id']), v['name'], {'description': v.get('descriptive', ''), 'use': v.get('use_case', '')}))
                    added += 1
                except urllib.error.HTTPError as e:
                    log('could not add library voice', v['name'], e.code, e.read()[:200])
        except Exception as e:
            log('library search failed:', e)

    for who, lines in (('rex', REX), ('nina', NINA)):
        for vid, name, lab in cand[who][:7]:
            body = {'text': '\n\n'.join(lines), 'model_id': model}
            if model == 'eleven_multilingual_v2':
                body['voice_settings'] = {'stability': 0.35 if who == 'rex' else 0.5, 'similarity_boost': 0.8, 'style': 0.35 if who == 'rex' else 0.15, 'use_speaker_boost': True}
            try:
                audio = http(f'https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128', body, H)
            except urllib.error.HTTPError as e:
                log('failed', who, name, e.code, e.read()[:300]); continue
            tmp = tempfile.mktemp(suffix='.mp3'); open(tmp, 'wb').write(audio)
            to_mp3(tmp, f'{OUT}/{who}-eleven-{slug(name)}.mp3')
            log(f'{who}-eleven-{slug(name)}.mp3', '|', name, '|', ', '.join(f'{k}: {x}' for k, x in lab.items() if x))
    log('ElevenLabs after:', used())


# ---------------- Gemini ----------------
GEM_REX = ['Fenrir', 'Puck', 'Charon', 'Sadachbia', 'Orus']
GEM_NINA = ['Kore', 'Sulafat', 'Despina', 'Gacrux', 'Vindemiatrix']
STYLE = {'rex': 'Read this as Rex, an excitable, warm, charismatic British TV game-show host with a southern English accent. Big energy, natural rhythm, smiling as he speaks:',
         'nina': 'Read this as Nina, a calm, warm, low-voiced and quietly confident British woman with a soft southern English accent, the numbers expert on a TV quiz. Relaxed, a little sultry, never bubbly:'}


def gemini(key):
    models = ['gemini-3.1-flash-tts-preview', 'gemini-2.5-flash-preview-tts', 'gemini-2.5-pro-preview-tts']
    model = None
    for who, names, lines in (('rex', GEM_REX, REX), ('nina', GEM_NINA, NINA)):
        for name in names:
            for m in ([model] if model else models):
                body = {'contents': [{'parts': [{'text': STYLE[who] + '\n\n' + '\n\n'.join(lines)}]}],
                        'generationConfig': {'responseModalities': ['AUDIO'],
                                             'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': name}}}}}
                try:
                    r = json.loads(http(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', body, {'x-goog-api-key': key}))
                except urllib.error.HTTPError as e:
                    log('gemini', m, name, e.code, e.read()[:300].decode(errors='replace'))
                    if e.code == 429:
                        time.sleep(30)
                    continue
                pcm = base64.b64decode(r['candidates'][0]['content']['parts'][0]['inlineData']['data'])
                tmp = tempfile.mktemp(suffix='.pcm'); open(tmp, 'wb').write(pcm)
                to_mp3(tmp, f'{OUT}/{who}-gemini-{name.lower()}.mp3', raw_pcm=True)
                model = m
                log(f'{who}-gemini-{name.lower()}.mp3', '| model', m)
                break


did = False
if os.environ.get('ELEVENLABS_API_KEY'):
    did = True
    try:
        eleven(os.environ['ELEVENLABS_API_KEY'].strip())
    except urllib.error.HTTPError as e:
        log('ElevenLabs error:', e.code, e.read()[:400])
    except Exception as e:
        log('ElevenLabs error:', repr(e))
if os.environ.get('GEMINI_API_KEY'):
    did = True
    try:
        gemini(os.environ['GEMINI_API_KEY'].strip())
    except Exception as e:
        log('Gemini error:', repr(e))
if not did:
    log('No ELEVENLABS_API_KEY or GEMINI_API_KEY secret found.')
open(f'{OUT}/info.txt', 'w').write('\n'.join(INFO) + '\n')
