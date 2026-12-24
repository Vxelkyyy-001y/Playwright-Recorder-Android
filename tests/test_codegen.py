import unittest

from playwright_recorder.codegen import generate_playwright_code


class CodegenTests(unittest.TestCase):
    def test_generates_click_and_fill(self):
        code = generate_playwright_code(
            "https://example.com",
            [
                {"action": "click", "locator": {"kind": "role", "role": "button", "value": "Continue"}},
                {"action": "fill", "locator": {"kind": "placeholder", "value": "Email"}, "value": "demo@example.com"},
            ],
        )
        self.assertIn('page.goto("https://example.com")', code)
        self.assertIn('page.get_by_role("button", name="Continue", exact=True).click()', code)
        self.assertIn('page.get_by_placeholder("Email", exact=True).fill("demo@example.com")', code)

    def test_passwords_are_expected_to_be_masked_by_recorder(self):
        code = generate_playwright_code(
            "https://example.com",
            [{"action": "fill", "locator": {"kind": "id", "value": "password"}, "value": "YOUR_PASSWORD", "sensitive": True}],
        )
        self.assertNotIn("my-real-password", code)
        self.assertIn("YOUR_PASSWORD", code)


if __name__ == "__main__":
    unittest.main()
