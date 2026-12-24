# Playwright Recorder Android

A Python-first Android browser recorder. It opens a website in an embedded Android WebView and injects a floating control panel into the page.

## MVP features

- Enter a URL and open it inside the app.
- Tap **RECORD** in the floating panel.
- The control changes to **UNRECORD**, and **RESET** remains visible.
- Tap **UNRECORD** to generate a Python Playwright script.
- Tap **VIEW CODE** to inspect the generated code, then **COPY CODE**.
- Tap **RESET** to clear the current recording and generated script.
- Password, one-time-code, token, and payment-card-like fields are replaced with placeholders instead of being copied into the generated script.

## Technology

- Python application code
- BeeWare Toga for the native app UI and embedded Android WebView
- BeeWare Briefcase for Android packaging
- GitHub Actions for APK builds

No Kotlin source is used. Briefcase generates the native Android project needed to package and install the Python application.

## Build the APK

Push to `main`, or open **Actions → Build Android APK → Run workflow**. The workflow uploads a debug APK as an artifact named `Playwright-Recorder-APK`.

## Current limitations

This is an early recorder MVP, not the official Playwright Codegen implementation. It records common page interactions: clicks, text entry, select changes, checkbox/radio changes, and Enter presses. Some complex websites may need manual edits in the generated script. Browser popups, file uploads, CAPTCHA challenges, cross-origin frames, canvas controls, and some single-page-app navigation patterns may not be recorded reliably.

The app records interactions locally. It does not send recorded form values to a remote server. Sensitive fields are masked as placeholders such as `YOUR_PASSWORD`.

The generated Python script runs on a computer with Python and Playwright installed. The Android APK is the recorder, not a Playwright runtime.
