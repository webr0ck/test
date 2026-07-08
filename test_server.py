import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from server import create_policy_documents, make_handler


class ServerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        documents = create_policy_documents()

        cls.read_server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler("read", "test-token"))
        cls.read_server.policy_documents = documents
        cls.read_host, cls.read_port = cls.read_server.server_address
        cls.read_thread = threading.Thread(target=cls.read_server.serve_forever, daemon=True)
        cls.read_thread.start()

        cls.rw_server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler("rw", "test-token"))
        cls.rw_server.policy_documents = documents
        cls.rw_host, cls.rw_port = cls.rw_server.server_address
        cls.rw_thread = threading.Thread(target=cls.rw_server.serve_forever, daemon=True)
        cls.rw_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.read_server.shutdown()
        cls.rw_server.shutdown()
        cls.read_server.server_close()
        cls.rw_server.server_close()
        cls.read_thread.join(timeout=2)
        cls.rw_thread.join(timeout=2)

    def request(self, method, path, body=None, headers=None, rw=False):
        host = self.rw_host if rw else self.read_host
        port = self.rw_port if rw else self.read_port
        conn = HTTPConnection(host, port, timeout=5)
        payload = None if body is None else json.dumps(body)
        conn.request(method, path, body=payload, headers=headers or {})
        response = conn.getresponse()
        data = json.loads(response.read().decode("utf-8"))
        conn.close()
        return response.status, data

    def test_health(self):
        status, data = self.request("GET", "/health")

        self.assertEqual(status, 200)
        self.assertEqual(data, {"status": "ok"})

    def test_lists_seeded_policies(self):
        status, data = self.request("GET", "/policies")

        self.assertEqual(status, 200)
        self.assertEqual(len(data["policies"]), 10)

    def test_searches_by_type_department_and_string(self):
        status, data = self.request("GET", "/policies?type=network&department=IT%20Operations&q=firewall")

        self.assertEqual(status, 200)
        self.assertEqual([policy["id"] for policy in data["policies"]], ["network-segmentation"])

    def test_gets_single_policy(self):
        status, data = self.request("GET", "/policies/incident-response")

        self.assertEqual(status, 200)
        self.assertEqual(data["policy"]["department"], "Security")

    def test_read_only_listener_blocks_writes(self):
        status, data = self.request(
            "POST",
            "/policies/incident-response/lines",
            {"text": "Security validates containment before recovery begins."},
            {"content-type": "application/json"},
        )

        self.assertEqual(status, 403)
        self.assertEqual(data["error"], "Read-only listener does not allow writes")

    def test_rw_listener_requires_bearer_token(self):
        status, data = self.request(
            "POST",
            "/policies/incident-response/lines",
            {"text": "Security validates containment before recovery begins."},
            {"content-type": "application/json"},
            rw=True,
        )

        self.assertEqual(status, 401)
        self.assertEqual(data["error"], "Bearer token required")

    def test_rw_listener_adds_and_updates_policy_lines(self):
        headers = {
            "content-type": "application/json",
            "authorization": "Bearer test-token",
        }
        status, data = self.request(
            "POST",
            "/policies/incident-response/lines",
            {"text": "Security validates containment before recovery begins."},
            headers,
            rw=True,
        )

        self.assertEqual(status, 201)
        self.assertIn("Security validates containment", data["policy"]["lines"][-1])

        line_number = len(data["policy"]["lines"])
        status, data = self.request(
            "PATCH",
            f"/policies/incident-response/lines/{line_number}",
            {"text": "Security approves containment before recovery begins."},
            headers,
            rw=True,
        )

        self.assertEqual(status, 200)
        self.assertEqual(data["policy"]["lines"][-1], "Security approves containment before recovery begins.")

    def test_not_found(self):
        status, data = self.request("GET", "/missing")

        self.assertEqual(status, 404)
        self.assertEqual(data["error"], "Route not found")


if __name__ == "__main__":
    unittest.main()
