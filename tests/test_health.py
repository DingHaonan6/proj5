import json
import unittest
from urllib.request import urlopen

from proj5.server import build_server


class HealthEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = build_server("127.0.0.1", 0)
        cls.server_thread = __import__("threading").Thread(
            target=cls.server.serve_forever,
            daemon=True,
        )
        cls.server_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.server_thread.join(timeout=2)

    def test_health_endpoint(self):
        with urlopen(f"http://127.0.0.1:{self.server.server_port}/healthz") as response:
            self.assertEqual(response.status, 200)
            payload = json.load(response)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["service"], "proj5")


if __name__ == "__main__":
    unittest.main()
