"""Playwright Recorder Android application."""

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
        self._allow_navigation_url: str | None = None
        self._drain_lock = asyncio.Lock()
        self._poll_task: asyncio.Task | None = None

        self.address = toga.TextInput(
            value="https://example.com",
            placeholder="https://example.com",
            on_confirm=self.on_go,
            style=Pack(flex=1),
        )

        go_button = toga.Button(
            "GO",
            on_press=self.on_go,
            style=Pack(margin_left=6),
        )

        address_row = toga.Box(
            children=[self.address, go_button],
            style=Pack(direction=ROW, padding=8),
        )

        self.status = toga.Label(
            "Ready. Open a website, then tap RECORD in the floating panel.",
            style=Pack(padding=(0, 8, 8, 8)),
        )

        self.webview = toga.WebView(
            url="https://example.com",
            on_webview_load=self.on_webview_load,
            on_navigation_starting=self.on_navigation_starting,
            style=Pack(flex=1),
        )

        content = toga.Box(
            children=[
                address_row,
                self.status,
                self.webview,
            ],
            style=Pack(direction=COLUMN, flex=1),
        )

        self.main_window = toga.MainWindow(
            title="Playwright Recorder"
        )

        self.main_window.content = content
        self.main_window.show()

    async def on_running(self) -> None:
        self._poll_task = asyncio.create_task(
            self._poll_page()
        )

    def normalize_url(self, raw_url: str) -> str:
        url = (raw_url or "").strip()

        if not url:
            return ""

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        return url

    def on_go(self, widget: toga.Widget) -> None:
        url = self.normalize_url(self.address.value)

        if not url:
            self.status.text = "Enter a website URL first."
            return

        self.address.value = url

        if self.recording:
            self.events.append({
                "action": "goto",
                "url": url,
            })

        self._allow_navigation_url = url
        self.webview.url = url
        self.status.text = "Loading " + url

    async def on_webview_load(
        self,
        widget: toga.WebView,
        **kwargs: Any,
    ) -> None:

        active = "true" if self.recording else "false"

        script = RECORDER_JS.replace(
            "__RECORDER_ACTIVE__",
            active,
        )

        try:
            await widget.evaluate_javascript(script)
            await self._push_code_to_page()

            if self.recording:
                self.status.text = (
                    "Recording page interactions..."
                )

        except Exception as exc:
            self.status.text = (
                "Recorder injection warning: "
                + str(exc)[:120]
            )

    def on_navigation_starting(
        self,
        widget: toga.WebView,
        url: str,
        **kwargs: Any,
    ) -> bool:

        if self._allow_navigation_url == url:
            self._allow_navigation_url = None
            return True

        if not url.startswith(("http://", "https://")):
            return True

        asyncio.create_task(
            self._capture_then_navigate(url)
        )

        return False

    async def _capture_then_navigate(
        self,
        url: str,
    ) -> None:

        await self._drain_page()

        self.address.value = url
        self._allow_navigation_url = url
        self.webview.url = url

    async def _poll_page(self) -> None:
        while True:
            await asyncio.sleep(0.25)

            try:
                await self._drain_page()

            except Exception:
                continue

    async def _drain_page(self) -> None:

        async with self._drain_lock:

            raw = await self.webview.evaluate_javascript(
                "(() => {"
                " const events = Array.isArray(window.__pwRecorderEvents)"
                " ? window.__pwRecorderEvents.splice(0) : [];"
                " const control = window.__pwRecorderControl || null;"
                " window.__pwRecorderControl = null;"
                " return JSON.stringify({control, events});"
                "})()"
            )

        if not raw:
            return

        if isinstance(raw, dict):
            payload = raw

        else:
            try:
                payload = json.loads(str(raw))

            except (TypeError, ValueError):
                return

        if not isinstance(payload, dict):
            return

        control = payload.get("control")
        page_events = payload.get("events") or []

        # RESET
        if control == "reset":

            self.recording = False
            self.recording_start_url = ""

            self.events.clear()
            self.generated_code = ""

            self.status.text = (
                "Recording and generated code cleared."
            )

            await self._sync_page_state()
            return

        # RECORD
        if control == "record":

            self.recording = True

            self.recording_start_url = (
                self.webview.url
                or self.address.value
                or ""
            )

            self.events.clear()
            self.generated_code = ""

            self.status.text = (
                "Recording page interactions..."
            )

        # SAVE EVENTS
        if self.recording:

            for event in page_events:

                if isinstance(event, dict):
                    self.events.append(event)

        # UNRECORD
        if control == "stop":

            self.recording = False

            await self._finish_recording()

    async def _sync_page_state(self) -> None:

        try:
            state = (
                "true"
                if self.recording
                else "false"
            )

            await self.webview.evaluate_javascript(
                "if (window.__pwSetRecorderState) "
                "window.__pwSetRecorderState("
                + state
                + ");"
            )

            await self._push_code_to_page()

        except Exception:
            pass

    async def _finish_recording(self) -> None:

        self.generated_code = generate_playwright_code(
            self.recording_start_url,
            self.events,
        )

        self.status.text = (
            f"Recording stopped. Captured "
            f"{len(self.events)} action(s). "
            f"Open VIEW CODE to copy the script."
        )

        self._save_script()

        await self._sync_page_state()

    async def _push_code_to_page(self) -> None:

        encoded = json.dumps(
            self.generated_code,
            ensure_ascii=False,
        )

        await self.webview.evaluate_javascript(
            "if (window.__pwSetGeneratedCode) "
            "window.__pwSetGeneratedCode("
            + encoded
            + ");"
        )

    def _save_script(self) -> None:

        try:
            data_dir = Path(self.paths.data)
            data_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

            script_path = data_dir / "recorded_script.py"

            script_path.write_text(
                self.generated_code,
                encoding="utf-8",
            )

        except Exception:
            pass


def main() -> PlaywrightRecorderApp:

    return PlaywrightRecorderApp(
        formal_name="Playwright Recorder",
        app_id="com.vxelkyyy.playwrightrecorder",
        app_name="playwright_recorder",
        description=(
            "Record browser actions and generate "
            "Python Playwright code."
        ),
        author="Vxelkyyy-001y",
        version="0.1.0",
    )
