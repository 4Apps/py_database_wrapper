import os
import socket
import sys
import unittest
import warnings

from database_wrapper import DatabaseBackend


@unittest.skipUnless(sys.platform.startswith("linux"), "TCP_KEEPIDLE/TCP_USER_TIMEOUT and /proc are Linux-only")
class TestFixSocketTimeouts(unittest.TestCase):
    def test_closes_its_dup_and_keeps_the_options(self):
        backend = DatabaseBackend.__new__(DatabaseBackend)
        backend.connection_timeout = 5

        with socket.create_server(("127.0.0.1", 0)) as server:
            with socket.create_connection(server.getsockname()) as client:
                open_fds = len(os.listdir("/proc/self/fd"))
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always", ResourceWarning)
                    for _ in range(50):
                        backend.fix_socket_timeouts(client.fileno())

                self.assertEqual(len(os.listdir("/proc/self/fd")), open_fds)
                leaked = [w for w in caught if issubclass(w.category, ResourceWarning)]
                self.assertFalse(leaked, f"{len(leaked)} dups left for the garbage collector to close")
                self.assertEqual(client.getsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE), 1)
                self.assertEqual(client.getsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE), 5)


if __name__ == "__main__":
    unittest.main()
