"""Local encrypted credentials and transactional, UTC-month usage accounting."""
import base64
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt


class KeyVault:
    def __init__(self, path):
        self.path = Path(path)
        self.lock()

    def lock(self):
        self.cipher = None
        self.keys = {}
        self.salt = None
        self.version = None

    def unlock(self, password):
        self.lock()
        if len(password) < 12:
            raise ValueError('Use a vault password of at least 12 characters.')
        try:
            raw = self.path.read_bytes() if self.path.exists() else None
            salt = raw[:16] if raw else os.urandom(16)
            derived = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode())
            cipher = Fernet(base64.urlsafe_b64encode(derived))
            keys = json.loads(cipher.decrypt(raw[16:])) if raw else {}
            if not isinstance(keys, dict):
                raise ValueError()
        except (InvalidToken, ValueError, UnicodeError):
            raise ValueError('Wrong vault password or damaged vault. Existing keys were not changed.') from None
        self.cipher, self.salt, self.keys = cipher, salt, keys
        self.version = raw

    def save(self, provider, key):
        if self.cipher is None:
            raise ValueError('Unlock the vault first.')
        provider, key = provider.strip().casefold(), key.strip()
        if not provider or len(provider) > 80 or any(c in key for c in '\r\n'):
            raise ValueError('Enter a provider name and a single-line key.')
        current = self.path.read_bytes() if self.path.exists() else None
        if current != self.version:
            raise ValueError('Vault changed in another window. Unlock again before saving.')
        updated = dict(self.keys)
        if key:
            updated[provider] = key
        else:
            updated.pop(provider, None)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, temporary = tempfile.mkstemp(dir=self.path.parent)
        try:
            encrypted = self.salt + self.cipher.encrypt(json.dumps(updated).encode())
            with os.fdopen(fd, 'wb') as stream:
                stream.write(encrypted)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        self.keys = updated
        self.version = encrypted


class UsageStore:
    """Attempts count even on failure; unknown tokens keep their reservation."""
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Create privately before SQLite opens it, including on shared machines.
        fd = os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o600)
        os.close(fd)
        db = sqlite3.connect(self.path, timeout=10)
        db.execute('CREATE TABLE IF NOT EXISTS limits (provider TEXT PRIMARY KEY, requests INTEGER, tokens INTEGER, output INTEGER)')
        db.execute('CREATE TABLE IF NOT EXISTS usage (id INTEGER PRIMARY KEY, provider TEXT, month TEXT, reserved INTEGER, input INTEGER, output INTEGER)')
        try:
            with db:
                yield db
        finally:
            db.close()

    def limits(self, provider):
        with self.connect() as db:
            row = db.execute('SELECT requests,tokens,output FROM limits WHERE provider=?', (provider,)).fetchone()
        return row or (100, 100000, 4000)

    def set_limits(self, provider, requests, tokens, output):
        if any(type(n) is not int or n < 0 for n in (requests, tokens, output)) or not 1 <= output <= 32000:
            raise ValueError('Limits must be nonnegative; output must be 1–32000.')
        with self.connect() as db:
            db.execute('INSERT OR REPLACE INTO limits VALUES (?,?,?,?)', (provider, requests, tokens, output))

    @staticmethod
    def month():
        return datetime.now(timezone.utc).strftime('%Y-%m')

    def stats(self, provider):
        with self.connect() as db:
            return db.execute('SELECT COUNT(*),COALESCE(SUM(input),0),COALESCE(SUM(output),0),COALESCE(SUM(reserved),0) FROM usage WHERE provider=? AND month=?', (provider, self.month())).fetchone()

    def reserve(self, provider, tokens=0):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            limits = db.execute('SELECT requests,tokens,output FROM limits WHERE provider=?', (provider,)).fetchone() or (100, 100000, 4000)
            count, used = db.execute('SELECT COUNT(*),COALESCE(SUM(COALESCE(input,0)+COALESCE(output,0)+reserved),0) FROM usage WHERE provider=? AND month=?', (provider, self.month())).fetchone()
            if count >= limits[0] or (tokens and used + tokens > limits[1]):
                raise ValueError('Local monthly API limit reached. Review usage and limits in Settings.')
            return db.execute('INSERT INTO usage(provider,month,reserved) VALUES (?,?,?)', (provider, self.month(), tokens)).lastrowid

    def complete(self, identifier, usage):
        if not isinstance(usage, dict):
            return
        incoming, outgoing = usage.get('input_tokens'), usage.get('output_tokens')
        if any(type(n) is not int or n < 0 for n in (incoming, outgoing)):
            return
        with self.connect() as db:
            db.execute('UPDATE usage SET input=?,output=?,reserved=0 WHERE id=?', (incoming, outgoing, identifier))
