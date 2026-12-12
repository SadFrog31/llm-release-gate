import pytest

from gate import protocol


def test_freeze(monkeypatch):
    _, suite = protocol.verify()
    assert len(suite.cases) * len(protocol.SEEDS) * len(protocol.ROLES) == 48
    monkeypatch.setattr(protocol, "SEEDS", [1])
    with pytest.raises(ValueError, match="changed"):
        protocol.verify()
