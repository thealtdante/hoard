"""Cross-platform single-instance IPC using Qt6 QLocalServer/QLocalSocket."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

_SERVER_NAME = "hoard-desktop-instance-v1"


class SingleInstanceBridge(QObject):
    """Ensures one running Hoard instance and forwards --show / --toggle commands."""

    command_received = Signal(str)

    def __init__(self, server_name: str = _SERVER_NAME, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._server_name = server_name
        self._server: QLocalServer | None = None

    def try_send_to_existing(self, command: str = "show") -> bool:
        """Return True if an active instance received the command; False if none is running."""
        socket = QLocalSocket(self)
        socket.connectToServer(self._server_name)
        if not socket.waitForConnected(250):
            return False
        socket.write(command.encode("utf-8"))
        socket.flush()
        socket.waitForBytesWritten(250)
        socket.disconnectFromServer()
        return True

    def start_listening(self) -> None:
        QLocalServer.removeServer(self._server_name)
        server = QLocalServer(self)
        server.newConnection.connect(self._on_new_connection)
        if server.listen(self._server_name):
            self._server = server

    def _on_new_connection(self) -> None:
        if self._server is None:
            return
        while self._server.hasPendingConnections():
            client = self._server.nextPendingConnection()
            if client is None:
                continue
            client.readyRead.connect(lambda c=client: self._read_client(c))
            if client.bytesAvailable() > 0:
                self._read_client(client)

    def _read_client(self, client: QLocalSocket) -> None:
        data = bytes(client.readAll()).decode("utf-8", errors="ignore").strip()
        if data:
            self.command_received.emit(data)
        client.disconnectFromServer()
        client.deleteLater()
