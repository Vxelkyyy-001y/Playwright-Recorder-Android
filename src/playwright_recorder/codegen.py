"""Generate readable Python Playwright scripts from recorder events."""

import json
from typing import Any


def _quoted(value: Any) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def locator_expression(locator: dict[str, Any] | None) -> str:
    locator = locator or {}
    kind = locator.get("kind", "css")
    value = str(locator.get("value", ""))

    if kind == "testid":
        return f"page.get_by_test_id({_quoted(value)})"
    if kind == "label":
        return f"page.get_by_label({_quoted(value)}, exact=True)"
    if kind == "placeholder":
        return f"page.get_by_placeholder({_quoted(value)}, exact=True)"
    if kind == "role":
        role = str(locator.get("role", "button"))
        return f"page.get_by_role({_quoted(role)}, name={_quoted(value)}, exact=True)"
    if kind == "id":
        return f"page.locator({_quoted('#' + value)})"
    if kind == "name":
        tag = str(locator.get("tag", "input"))
        escaped_value = value.replace("\\", "\\\\").replace('"', '\\"')
        selector = f'{tag}[name="{escaped_value}"]'
        return f"page.locator({_quoted(selector)})"
    return f"page.locator({_quoted(value)})"


def generate_playwright_code(start_url: str, events: list[dict[str, Any]]) -> str:
    """Convert captured events into a standalone sync Playwright script."""
    lines = [
        "from playwright.sync_api import sync_playwright",
        "",
        "",
        "def run():",
        "    with sync_playwright() as playwright:",
        "        browser = playwright.chromium.launch(headless=False)",
        "        page = browser.new_page()",
    ]
    if start_url:
        lines.append(f"        page.goto({_quoted(start_url)})")

    for event in events:
        action = event.get("action")
        if action == "goto":
            lines.append(f"        page.goto({_quoted(event.get('url', ''))})")
            continue

        expression = locator_expression(event.get("locator"))
        if action == "click":
            lines.append(f"        {expression}.click()")
        elif action == "fill":
            value = event.get("value", "")
            if event.get("sensitive"):
                lines.append("        # Replace the placeholder with a test credential before running.")
            lines.append(f"        {expression}.fill({_quoted(value)})")
        elif action == "select":
            lines.append(f"        {expression}.select_option({_quoted(event.get('value', ''))})")
        elif action == "check":
            lines.append(f"        {expression}.check()")
        elif action == "uncheck":
            lines.append(f"        {expression}.uncheck()")
        elif action == "press":
            lines.append(f"        {expression}.press({_quoted(event.get('key', 'Enter'))})")

    lines.extend([
        "        browser.close()",
        "",
        "",
        'if __name__ == "__main__":',
        "    run()",
        "",
    ])
    return "\n".join(lines)
