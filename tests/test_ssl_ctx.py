"""Tests for cross-platform SSL context resolution."""

from __future__ import annotations

import builtins
import ssl
import unittest
from unittest.mock import patch

from baixar.config import default_ssl_context


class DefaultSslContextTests(unittest.TestCase):
    def test_returns_ssl_context_with_truststore(self) -> None:
        ctx = default_ssl_context()
        self.assertIsInstance(ctx, ssl.SSLContext)
        self.assertEqual(ctx.__class__.__module__, "truststore._api")

    def test_falls_back_to_certifi_when_truststore_unavailable(self) -> None:
        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name == "truststore":
                raise ImportError("no truststore")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=fake_import):
            ctx = default_ssl_context()

        self.assertIs(type(ctx), ssl.SSLContext)


if __name__ == "__main__":
    unittest.main()
