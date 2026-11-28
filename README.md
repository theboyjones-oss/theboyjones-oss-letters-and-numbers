# Letters & Numbers

A letters, numbers and conundrum word game for Android. Fully offline: the game is a single HTML page in `app/src/main/assets/`, shown in a WebView.

Every push to `main` builds a signed APK and publishes it as the latest release.

**Latest APK:** https://github.com/theboyjones-oss/theboyjones-oss-letters-and-numbers/releases/latest/download/LettersAndNumbers.apk

All builds are signed with the same key (`app/release.jks`), so each new APK installs over the previous one.

`web/` holds the browser version of the same game.

## Presenters

Rex hosts and Nina runs the numbers round. Every line they can say is in `voices/build_script.py`
(run it to rebuild `voices/script.json`). The build turns each line into a voice clip:

- **Rex:** Supertonic 3, the same AI voices BookTalk uses, blended like BookTalk's Burt and given BookTalk-style excitement (faster, slightly higher pitch). Settings: `voices/rex.json`.
- **Nina:** Kyutai Pocket TTS cloning a real English woman's voice from Kyutai's collection (BookTalk's Anna). Settings: `voices/nina.json`.

Clips are cached, so they are only remade when the script or voice settings change. Any line without a clip falls back to the phone's own British voices.

## Editing the game

Edit `web/game.src.html`, then run `python3 tools/build_game.py` to rebuild `web/index.html` and the app's copy.
