import importlib.util
import unittest
import urllib.error
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("smoke_test", "tests/smoke_test.py")
smoke_test = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke_test)


class Response:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return b'{"status":"ok"}'


class SmokeTestRetries(unittest.TestCase):
    @patch.object(smoke_test.time, "sleep")
    @patch.object(smoke_test.urllib.request, "urlopen")
    def test_retries_transient_dns_failure(self, urlopen, sleep):
        urlopen.side_effect = [
            urllib.error.URLError("Temporary failure in name resolution"),
            _JsonResponse({"status": "ok"}),
        ]

        result = smoke_test.call("/health")

        self.assertEqual(result, {"status": "ok"})
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(smoke_test.RETRY_DELAY_SECONDS)

    @patch.object(smoke_test.urllib.request, "urlopen")
    def test_does_not_retry_permanent_http_error(self, urlopen):
        urlopen.side_effect = urllib.error.HTTPError(
            smoke_test.BASE + "/health", 404, "Not Found", None, None
        )

        with self.assertRaises(urllib.error.HTTPError):
            smoke_test.call("/health")

        self.assertEqual(urlopen.call_count, 1)


class _JsonResponse(Response):
    def __init__(self, data):
        self.data = data

    def read(self):
        return __import__("json").dumps(self.data).encode()

    def __iter__(self):
        return iter(self.read())
