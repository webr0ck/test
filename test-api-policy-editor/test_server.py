import asyncio
import unittest
from unittest import mock

import server


class PolicyEditorServerTest(unittest.TestCase):
    def setUp(self):
        self.auth_token = server._injected_auth.set("Basic dGVzdDp0b2tlbg==")

    def tearDown(self):
        server._injected_auth.reset(self.auth_token)

    @mock.patch("server._write", new_callable=mock.AsyncMock)
    def test_add_policy_line_editor(self, write):
        write.return_value = {"policy": {"id": "remote-access"}}

        result = asyncio.run(
            server.add_policy_line_editor("remote-access", " Require phishing-resistant MFA. ")
        )

        write.assert_awaited_once_with(
            "POST",
            "/policies/remote-access/lines",
            "Require phishing-resistant MFA.",
        )
        self.assertEqual("remote-access", result["policy"]["id"])

    @mock.patch("server._write", new_callable=mock.AsyncMock)
    def test_update_policy_line_editor(self, write):
        write.return_value = {"policy": {"id": "remote-access"}}

        asyncio.run(
            server.update_policy_line_editor("remote-access", 2, "Require FIDO2 MFA.")
        )

        write.assert_awaited_once_with(
            "PATCH",
            "/policies/remote-access/lines/2",
            "Require FIDO2 MFA.",
        )

    def test_missing_basic_auth_fails_closed(self):
        server._injected_auth.set("")
        with self.assertRaisesRegex(PermissionError, "No Basic credential"):
            server._authorization_header()

    def test_invalid_line_number_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            asyncio.run(
                server.update_policy_line_editor("remote-access", True, "Replacement")
            )


if __name__ == "__main__":
    unittest.main()
