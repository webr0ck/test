import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from server import TestApiHandler


class ServerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), TestApiHandler)
        cls.host, cls.port = cls.server.server_address
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path, body=None, headers=None):
        conn = HTTPConnection(self.host, self.port, timeout=5)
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

    def test_get_echo(self):
        status, data = self.request("GET", "/echo?message=hello&tag=a&tag=b")

        self.assertEqual(status, 200)
        self.assertEqual(data["method"], "GET")
        self.assertEqual(data["query"]["message"], ["hello"])
        self.assertEqual(data["query"]["tag"], ["a", "b"])

    def test_post_echo(self):
        status, data = self.request(
            "POST",
            "/echo",
            {"message": "hello"},
            {"content-type": "application/json"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(data, {"method": "POST", "body": {"message": "hello"}})

    def test_not_found(self):
        status, data = self.request("GET", "/missing")

        self.assertEqual(status, 404)
        self.assertEqual(data["error"], "Route not found")


if __name__ == "__main__":
    unittest.main()
