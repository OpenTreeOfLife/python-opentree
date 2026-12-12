import os
import socket
import threading
import time
import unittest
from unittest import mock

import requests

from opentree import OpenTree


class SilentServer(object):
    """Accepts TCP connections on localhost and never answers."""

    def __init__(self):
        self.listener = socket.socket()
        self.listener.bind(('127.0.0.1', 0))
        self.listener.listen()
        self.port = self.listener.getsockname()[1]
        self.held = []
        self.thread = threading.Thread(target=self._accept, daemon=True)
        self.thread.start()

    def _accept(self):
        while True:
            try:
                connection, _ = self.listener.accept()
            except OSError:
                return
            self.held.append(connection)

    def close(self):
        self.listener.close()
        for connection in self.held:
            connection.close()


class TestTimeout(unittest.TestCase):
    def setUp(self):
        self.server = SilentServer()
        self.addCleanup(self.server.close)

    def assert_times_out(self, call):
        start = time.monotonic()
        self.assertRaises(requests.exceptions.Timeout, call)
        self.assertLess(time.monotonic() - start, 5)

    def test_api_call_times_out(self):
        ot = OpenTree(api_endpoint='127.0.0.1:{}'.format(self.server.port), timeout=0.5)
        self.assert_times_out(ot.about)

    def test_files_server_call_times_out(self):
        ot = OpenTree(timeout=0.5)
        proxy = 'http://127.0.0.1:{}'.format(self.server.port)
        with mock.patch.dict(os.environ, {'HTTPS_PROXY': proxy, 'https_proxy': proxy}):
            self.assert_times_out(lambda: ot.get_subproblem_size_info('opentree12.3'))


if __name__ == '__main__':
    unittest.main()
