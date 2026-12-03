"""File storage behind an interface. LocalStorage now; AzureBlobStorage later with the same methods."""
import hashlib
import os
import uuid
from typing import Protocol
from . import config


class Storage(Protocol):
    def put(self, filename: str, data: bytes) -> tuple[str, str]:  # returns (storage_key, sha256)
        ...

    def get(self, key: str) -> bytes: ...


class LocalStorage:
    def __init__(self, root: str):
        self.root = os.path.abspath(root)
        os.makedirs(self.root, exist_ok=True)

    def put(self, filename: str, data: bytes) -> tuple[str, str]:
        sha = hashlib.sha256(data).hexdigest()
        safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in filename)[-120:]
        key = f"{uuid.uuid4().hex}/{safe}"
        path = os.path.join(self.root, key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return key, sha

    def get(self, key: str) -> bytes:
        path = os.path.abspath(os.path.join(self.root, key))
        if not path.startswith(self.root):
            raise ValueError("bad key")
        with open(path, "rb") as f:
            return f.read()


# class AzureBlobStorage:  # TODO when Azure creds exist: azure-storage-blob, put()/get() + SAS signed URLs.

storage: Storage = LocalStorage(config.STORAGE_DIR)
