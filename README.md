# Playwright Recorder Android — rebuilt baseline

This is a cleaned-up Python/Toga baseline for the Android recorder. The app uses an embedded WebView and injects an in-page floating panel with `RECORD`, `UNRECORD`, `RESET`, `VIEW CODE`, and `COPY CODE` controls.

## What changed from the earlier build

- Removed all `padding` style arguments from Toga `Pack` layouts. Toga's Pack layout uses margins, not padding.
- Simplified the application startup layout to basic `ROW`, `COLUMN`, and `flex` properties.
- Removed custom navigation cancellation/replay. Normal WebView navigation is allowed.
- Kept a single polling task, started only after Toga's event loop starts.
- Added tests that parse generated Python code and verify password placeholders.

## Build

Push the contents of this folder to the `main` branch of the GitHub repository. GitHub Actions runs the Briefcase Android build and uploads `Playwright-Recorder-APK` as an artifact.

## Important limitation

A successful GitHub build only proves that packaging completed. It does not prove the APK has been tested on a physical Android device. This rebuilt baseline has been checked with Python syntax and unit tests in this workspace, but still requires an on-device launch test.

The recorder captures common interactions (clicks, text entry, select changes, checkbox/radio state, and Enter). Sensitive inputs are replaced with `YOUR_PASSWORD`. Some cross-origin navigation, embedded frames, CAPTCHA, file uploads, and custom controls may not be captured. The generated code is Python Playwright code intended to run on a computer with Playwright installed; the Android app is a recorder, not the Playwright runtime.
