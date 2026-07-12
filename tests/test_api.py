"""End-to-end tests for /api/emailchecker.

These hit a live server, so start it first (and make sure Ollama is serving
llama3.1):

    uvicorn app.server:app --port 8000
    python -m unittest discover tests
"""

import json
import re
import unittest

import requests

BASE_URL = "http://localhost:8000"
EMAIL_CHECKER_URL = f"{BASE_URL}/api/emailchecker"

# The checks the prompt in app/server.py asks the model to return.
EXPECTED_CHECKS = {
    "grammatical_error",
    "callToAction",
    "confidentialInfo",
    "notPersonalized",
    "phishingPhrases",
    "fakeAlert",
    "suspiciousEncoding",
    "urgencyCheck",
    "fakeOffer",
}
EXPECTED_FIELDS = {"result", "english_justification", "arabic_justification"}

BENIGN_EMAIL = """Hi Omar,

Thank you for giving us the chance to review your application for the 2024
Internship. Your interest means a lot to us.
"""

PHISHING_EMAIL = """URGENT: Your account has been suspended!

Verify your account within 24 hours or it will be closed permanently. Click
here and confirm your password and credit card number immediately.
"""


def server_is_up():
    try:
        requests.get(BASE_URL, timeout=2)
        return True
    except requests.RequestException:
        return False


def check_email(body):
    """POST an email body and return the parsed check dict."""
    response = requests.post(EMAIL_CHECKER_URL, json={"text": body}, timeout=120)
    response.raise_for_status()
    content = response.json()["response"]["content"]
    # The model often wraps its JSON in a ```json ... ``` fence.
    fenced = re.search(r"```(?:json)?\s*(.*?)```", content, re.DOTALL)
    return json.loads(fenced.group(1) if fenced else content)


@unittest.skipUnless(server_is_up(), f"no server listening on {BASE_URL}")
class TestEmailChecker(unittest.TestCase):
    def test_returns_every_check_in_the_expected_shape(self):
        checks = check_email(BENIGN_EMAIL)

        self.assertEqual(EXPECTED_CHECKS, EXPECTED_CHECKS & set(checks))
        for name in EXPECTED_CHECKS:
            with self.subTest(check=name):
                self.assertLessEqual(EXPECTED_FIELDS, set(checks[name]))
                self.assertIsInstance(checks[name]["result"], bool)

    def test_flags_a_phishing_email(self):
        checks = check_email(PHISHING_EMAIL)

        flagged = [name for name, c in checks.items() if c.get("result") is True]
        self.assertTrue(flagged, "phishing email raised no checks")


if __name__ == "__main__":
    unittest.main()
