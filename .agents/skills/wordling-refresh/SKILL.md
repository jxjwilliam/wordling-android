---
name: wordling-refresh
description: Refresh the Wordling Android app from its Turso vocabulary. Use whenever William asks to update/sync termvault, regenerate Wordling audio, or rebuild the APK from the current Turso database. Runs the repository workflow that exports active English-to-Chinese entries, creates bundled M4A speech, and builds the debug APK.
---

# Refresh Wordling from Turso

Use this skill for requests to refresh the Wordling app from its current Turso database.

## Project and workflow

The project is `/Users/william.jiang/my-tests/my-android/wordling`. Run its entry point:

```sh
./update_wordling.sh
```

The script changes to the project directory itself, then:

1. Reads `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN` from the local `.env.local` and exports active `en-to-zh` entries from the `entries` table into `app/src/main/assets/termvault.txt`.
2. Runs `python3 regenerate_wordling_audio.py`, which matches the new list against the prior export. It keeps existing audio for unchanged English–Chinese pairs, generates clips only for new or changed pairs, and deletes audio for removed pairs. When list positions shift, it copies the existing clip to the new numbered position without synthesizing it again. Chinese `/` separators are omitted from speech.
3. Runs `./gradlew assembleDebug`.
4. Copies the build to `outputs/Wordling-debug.apk`.

## Safety and reporting

- Treat `.env.local` as secret. Never print its values, copy it into logs, add it to Git, or package it into the APK.
- The export query is read-only and selects only unarchived English-to-Chinese entries. A failed export must stop the pipeline before audio generation or the Android build.
- Refreshing syncs the bundled vocabulary and audio to the current database contents while retaining unchanged clips. Run the workflow when the user asks to refresh or rebuild; do not ask for an extra confirmation for that requested action.
- Do not commit or push unless the user asks for it.
- The app expects `.m4a` assets, so keep that extension; the APK itself is the Android deliverable.
- If the workflow fails, report the stage that failed and the safe next step. Never report credential values.
- On success, report the exported entry count, the APK path, and that the build completed. Keep the response concise.
