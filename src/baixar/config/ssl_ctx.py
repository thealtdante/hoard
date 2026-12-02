"""Cross-platform SSL context using bundled certifi CA certificates."""

from __future__ import annotations

import ssl


def default_ssl_context() -> ssl.SSLContext:
    """Return an SSLContext backed by certifi's CA bundle when available."""
    try:
        import certifi

        ca_file = certifi.where()
        if ca_file:
            return ssl.create_default_context(cafile=ca_file)
    except Exception:
        pass
    return ssl.create_default_context()
