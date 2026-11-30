# Publishing on Google Play

Everything Google Play asks for is in this folder, and every build attaches **LettersAndNumbers-GooglePlay.aab** to the latest release:
https://github.com/theboyjones-oss/theboyjones-oss-letters-and-numbers/releases/latest

1. Create a Google Play developer account at https://play.google.com/console (one-off $25 fee and identity check).
2. **Create app**: name "Letters & Numbers", game, free.
3. **Play App Signing**: choose "Use my own key" (upload key). The app is signed with `app/release.jks`, alias `letters`.
4. Upload the .aab to **Testing › Closed testing**. New personal accounts must run a closed test with at least 12 testers for 14 days before going to Production.
5. Fill in the store listing, content rating, data safety and target audience using LISTING.md.
6. **Google sign-in**: Play re-signs the app with its own key. In Google Cloud Console, add the SHA-1 from Play Console › Setup › App signing to the Android OAuth client (package `com.theboyjones.lettersnumbers`), alongside the existing one, or sign-in won't work in the Play version.
