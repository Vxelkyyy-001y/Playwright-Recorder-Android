"""Minimal Toga Android shell for the Playwright recorder.

This version deliberately uses only basic Pack layout properties. It avoids
navigation interception and keeps the recorder controls inside the WebView.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW

from .codegen import generate_playwright_code
from .recorder_js import RECORDER_JS


class PlaywrightRecorderApp(toga.App):
    def startup(self) -> None:
        self.recording = False
        self.recording_start_url = ""
        self.events: list[dict[str, Any]] = []
        self.generated_code = ""
        self._poll_task: asyncio.Task | None = None
        self._closing = False

        self.address = toga.TextInput(
            value="https://example.com",
            placeholder="Enter website URL",
            style=Pack(flex=1),
            on_confirm=self.on_go,
        )
        self.go_button = toga.Button("GO", on_press=self.on_go)
        self.address_row = toga.Box(
            children=[self.address, self.go_button],
            style=Pack(direction=ROW),
        )
        self.status = toga.Label("Ready — open a website, then tap RECORD.")

        self.webview = toga.WebView(
            url="https://example.com",
            on_webview_load=self.on_webview_load,
            style=Pack(flex=1),
        )

        root = toga.Box(
            children=[self.address_row, self.status, self.webview],
            style=Pack(direction=COLUMN, flex=1),
        )
        self.main_window = toga.MainWindow(title="Playwright Recorder")
        self.main_window.content = root
        self.main_window.show()

    async def on_running(self) -> None:
        # Start one lightweight poller after Toga's event loop is available.
        if self._poll_task is None:
            self._poll_task = asyncio.create_task(self._poll_page())

    def on_exit(self) -> bool:
        self._closing = True
        if self._poll_task is not None:
            self._poll_task.cancel()
        return True

    @staticmethod
    def normalize_url(value: str | None) -> str:
        url = (value or "").strip()
        if not url:
            return ""
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        return url

    def on_go(self, widget: toga.Widget, **kwargs: Any) -> None:
        url = self.normalize_url(self.address.value)
        if not url:
            self.status.text = "Enter a website URL first."
            return

        self.address.value = url
        if self.recording:
            self.events.append({"action": "goto", "url": url})
        self.status.text = "Loading " + url
        self.webview.url = url

    async def on_webview_load(
        self, widget: toga.WebView, **kwargs: Any
    ) -> None:
        """Install the in-page recorder whenever a document finishes loading."""
        try:
            script = RECORDER_JS.replace(
                "__RECORDER_ACTIVE__",
                "true" if self.recording else "false",
            )
            await widget.evaluate_javascript(script)
            await self._push_code_to_page()
            if self.recording:
                self.status.text = "Recording is active on this page."
            else:
                self.status.text = "Page ready — tap RECORD to begin."
        except Exception as exc:
            self.status.text = "Recorder setup failed: " + str(exc)[:100]

    async def _poll_page(self) -> None:
        while not self._closing:
            await asyncio.sleep(0.35)
            try:
                await self._drain_page()
            except asyncio.CancelledError:
                raise
            except Exception:
                # A page can be between navigations while JavaScript is unavailable.
                continue

    async def _drain_page(self) -> None:
        raw = await self.webview.evaluate_javascript(
            "(() => {"
            " const events = Array.isArray(window.__pwRecorderEvents)"
            " ? window.__pwRecorderEvents.splice(0) : [];"
            " const control = window.__pwRecorderControl || null;"
            " window.__pwRecorderControl = null;"
            " return JSON.stringify({control, events});"
            "})()"
        )
        if raw is None or raw == "":
            return

        try:
            payload = raw if isinstance(raw, dict) else json.loads(str(raw))
        except (TypeError, ValueError):
            return
        if not isinstance(payload, dict):
            return

        control = payload.get("control")
        page_events = payload.get("events") or []

        if control == "reset":
            self.recording = False
            self.recording_start_url = ""
            self.events.clear()
            self.generated_code = ""
            self._save_script()
            self.status.text = "Recording and generated code cleared."
            await self._sync_page_state()
            return

        if control == "record":
            self.recording = True
            self.recording_start_url = self.webview.url or self.address.value or ""
            self.events.clear()
            self.generated_code = ""
            self.status.text = "Recording page interactions..."

        if self.recording:
            for event in page_events:
                if isinstance(event, dict):
                    self.events.append(event)

        if control == "stop":
            self.recording = False
            await self._finish_recording()

    async def _sync_page_state(self) -> None:
        try:
            state = "true" if self.recording else "false"
            await self.webview.evaluate_javascript(
                "if (window.__pwSetRecorderState) "
                "window.__pwSetRecorderState(" + state + ");"
            )
            await self._push_code_to_page()
        except Exception:
            pass

    async def _finish_recording(self) -> None:
        self.generated_code = generate_playwright_code(
            self.recording_start_url,
            self.events,
        )
        self._save_script()
        self.status.text = (
            f"Recording stopped — {len(self.events)} action(s) captured. "
            "Open VIEW CODE in the floating panel."
        )
        await self._sync_page_state()

    async def _push_code_to_page(self) -> None:
        encoded = json.dumps(self.generated_code, ensure_ascii=False)
        await self.webview.evaluate_javascript(
            "if (window.__pwSetGeneratedCode) "
            "window.__pwSetGeneratedCode(" + encoded + ");"
        )

    def _save_script(self) -> None:
        try:
            data_dir = Path(self.paths.data)
            data_dir.mkdir(parents=True, exist_ok=True)
            (data_dir / "recorded_script.py").write_text(
                self.generated_code,
                encoding="utf-8",
            )
        except Exception:
            # The code remains available in the WebView's VIEW CODE panel.
            pass


def main() -> PlaywrightRecorderApp:
    return PlaywrightRecorderApp(
        formal_name="Playwright Recorder",
        app_id="com.vxelkyyy.playwrightrecorder",
        app_name="playwright_recorder",
        description="Record website interactions and generate Python Playwright code.",
        author="Vxelkyyy-001y",
        version="0.2.0",
    )
