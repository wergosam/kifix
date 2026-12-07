"""Einzelinstanz: lokaler Server für Nachrichten weiterer kifix-Aufrufe."""

from PyQt6.QtNetwork import QLocalServer

from ..konfig import IPC_PFAD


def ipc_server_starten(win):
    """Lauscht auf Nachrichten weiterer kifix-Aufrufe (nur für den eigenen Benutzer erreichbar)."""
    server = QLocalServer(win)
    QLocalServer.removeServer(IPC_PFAD)   # alte Socket-Datei einer abgestürzten Instanz entfernen
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if server.listen(IPC_PFAD):
        server.newConnection.connect(lambda: win.ipc_verbindung(server))
    return server
