"""Cross-platform SSL context using OS native trust store with certifi fallback."""

from __future__ import annotations

import ssl


def default_ssl_context() -> ssl.SSLContext:
    """Return an SSLContext backed by the OS trust store, falling back to certifi."""
    try:
        import truststore

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:
        pass
    try:
        import certifi

        ca_file = certifi.where()
        if ca_file:
            return ssl.create_default_context(cafile=ca_file)
    except Exception:
        pass
    return ssl.create_default_context()
