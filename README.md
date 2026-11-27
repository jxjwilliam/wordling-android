# Wordling — Offline Vocabulary Listening for Android

A compact native Android app that randomly plays English vocabulary entries from `termvault.txt`, followed by their Mandarin meanings. The vocabulary and prerecorded audio are bundled in the app, so playback works offline.

## Features

- English–Chinese terms loaded from `termvault.txt`
- Random order without repeats until the current round finishes
- English pronunciation followed by a Mandarin meaning
- The vocabulary card adapts to smaller screens and large text; long word pairs can scroll while playback controls remain visible
- Bundled audio; no network, microphone, online translation, or runtime voice API
- Play/pause, replay, next/previous controls in the app, on supported headphones, and through Android media controls

## Build

Requirements: JDK 17, Android SDK Platform 36, Android Build Tools 36.0.0.

```sh
./gradlew assembleDebug
```

The debug APK is written to `app/build/outputs/apk/debug/app-debug.apk`. The app supports Android 8.0 (API 26) and newer.

## Refresh vocabulary and audio (macOS)

The full workflow reads the active English-to-Chinese vocabulary from Turso using `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN` in the local `.env.local`, writes `app/src/main/assets/termvault.txt`, generates its speech clips, builds the debug APK, and copies it to `outputs/Wordling-debug.apk`:

```sh
./update_wordling.sh
```

The workflow selects unarchived `en-to-zh` entries, sorted alphabetically. It reuses the audio for unchanged English–Chinese pairs, generates clips only for new or changed entries, and removes clips for deleted entries. Existing clips remain byte-for-byte unchanged when their vocabulary position stays the same; if the list order shifts, the clips are copied to the matching numbered positions without speech being regenerated. It uses macOS `say` (Samantha for English and Tingting for Mandarin) and FFmpeg; install FFmpeg with `brew install ffmpeg` if needed. Each entry has one `app/src/main/assets/audio/wNNN.m4a` clip; `/` and `／` in Chinese meanings are omitted from speech. JDK 17 and Android SDK Platform 36 are needed to build the APK. Keep `.env.local` private; the workflow does not print or package its credentials.

## 中文简介

Wordling 是一个离线 Android 词汇听力应用。它从内置的 `termvault.txt` 中随机播放英文词条和普通话释义。词库卡片会适配较小屏幕和较大字体；内容较长时可以在卡片内滚动，播放控制仍保持可见。词库与发音音频均随应用安装；支持耳机和锁屏媒体控制。
