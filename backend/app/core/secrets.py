import os
from abc import ABC, abstractmethod


class SecretsProvider(ABC):
    @abstractmethod
    def get(self, key: str) -> str:
        raise NotImplementedError


class EnvSecretsProvider(SecretsProvider):
    """Local-dev secrets backend. Swap for a cloud secrets-manager-backed
    provider in production by pointing `provider` at a different implementation
    of SecretsProvider — callers only ever go through get_secret()."""

    def get(self, key: str) -> str:
        value = os.environ.get(key)
        if value is None:
            raise KeyError(f"secret '{key}' is not set")
        return value


provider: SecretsProvider = EnvSecretsProvider()


def get_secret(key: str) -> str:
    return provider.get(key)
