import socket
import unittest
from unittest.mock import patch

from services.accessibility_scanner import _resolve_public_address


class ResolvePublicAddressTests(unittest.TestCase):
    @patch("services.accessibility_scanner.socket.getaddrinfo")
    def test_prefers_ipv4_when_dns_returns_ipv6_first(self, getaddrinfo):
        getaddrinfo.return_value = [
            (
                socket.AF_INET6,
                socket.SOCK_STREAM,
                6,
                "",
                ("2600:140f:3:119c::790", 443, 0, 0),
            ),
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("93.184.216.34", 443),
            ),
        ]

        address = _resolve_public_address("example.test", 443)

        self.assertEqual(address, "93.184.216.34")
