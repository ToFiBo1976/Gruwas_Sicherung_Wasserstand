import os
import ftplib
import hashlib
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import socket

HOST = os.environ["FTP_HOST"]
USER = os.environ["FTP_USER"]
PASSWORD = os.environ["FTP_PASSWORD"]
REMOTE_DIR = os.environ.get("FTP_REMOTE_DIR", "/upload2")

REMOTE_FILES = [
    "10344Gruwas_Industrie.xlt",
    "10345Gruwas_Wald.xlt",
]

BACKUP_DIR = Path("backups")
BACKUP_DIR.mkdir(exist_ok=True)

# Zeitstempel für die Sicherungen (deutsche Ortszeit)
stamp = datetime.now(
    ZoneInfo("Europe/Berlin")
).strftime("%Y-%m-%d_%H-%M-%S")

ftp_host = socket.gethostbyname(HOST)
print(f"FTP-Verbindung über IPv4: {ftp_host}")

with ftplib.FTP(ftp_host, timeout=60) as ftp:
    ftp.login(USER, PASSWORD)
    ftp.cwd(REMOTE_DIR)

    for remote_file in REMOTE_FILES:
        print(f"Prüfe: {remote_file}")

        data = bytearray()

        try:
            ftp.retrbinary(
                f"RETR {remote_file}",
                data.extend
            )
        except ftplib.error_perm as e:
            print(f"FEHLER beim Herunterladen von {remote_file}: {e}")
            raise

        content = bytes(data)

        if not content:
            print(f"WARNUNG: {remote_file} ist leer; keine Sicherung.")
            continue

        digest = hashlib.sha256(content).hexdigest()

        # Letzte Sicherung genau dieser Datei suchen
        previous = sorted(
            BACKUP_DIR.glob(f"*_{remote_file}")
        )

        if previous:
            last = previous[-1]
            old_digest = hashlib.sha256(
                last.read_bytes()
            ).hexdigest()

            if old_digest == digest:
                print(f"Unverändert: {remote_file}")
                continue

        # Neue Version speichern
        target = BACKUP_DIR / f"{stamp}_{remote_file}"
        target.write_bytes(content)

        print(f"Gesichert: {target}")
