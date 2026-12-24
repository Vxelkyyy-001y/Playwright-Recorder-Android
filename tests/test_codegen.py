import ast
import unittest

from playwright_recorder.codegen import generate_playwright_code, locator_expression


class CodegenTests(unittest.TestCase):
    def test_generates_valid_python(self):
        code = generate_playwright_code(
            "https://example.com",
            [
                {"action": "fill", "locator": {"kind": "placeholder", "value": "Email"}, "value": "test@example.com"},
                {"action": "click", "locator": {"kind": "role", "role": "button", "value": "Continue"}},
                {"action": "fill", "locator": {"kind": "name", "tag": "input", "value": 'user"name'}, "value": "abc"},
                {"action": "press", "locator": {"kind": "id", "value": "search"}, "key": "Enter"},
            ],
        )
        ast.parse(code)
        self.assertIn('page.goto("https://example.com")', code)
        self.assertIn('page.get_by_placeholder("Email", exact=True).fill("test@example.com")', code)

    def test_password_is_placeholder(self):
        code = generate_playwright_code(
            "https://example.com",
            [{"action": "fill", "locator": {"kind": "id", "value": "password"}, "value": "YOUR_PASSWORD", "sensitive": True}],
        )
        self.assertNotIn("real-secret", code)
        self.assertIn("YOUR_PASSWORD", code)
        self.assertIn("Replace the placeholder", code)

    def test_name_locator_quotes_safely(self):
        result = locator_expression({"kind": "name", "tag": "input", "value": 'a"b'})
        self.assertEqual(result, 'page.locator("input[name=\\\"a\\\\\\\"b\\\"]")')


if __name__ == "__main__":
    unittest.main()
