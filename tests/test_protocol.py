import pytest

from gate import protocol


def test_freeze(monkeypatch):
    _, suite = protocol.verify()
    assert len(suite.cases) * len(protocol.SEEDS) * len(protocol.ROLES) == 48
    monkeypatch.setattr(protocol, "SEEDS", [1])
    with pytest.raises(ValueError, match="changed"):
        protocol.verify()


@pytest.mark.parametrize(
    "field,value",
    [
        ("attempts", True),
        ("max_new_failures", False),
        ("attempts", 1.0),
        ("seeds", [17.0, 43]),
    ],
)
def test_standalone_manifest_types(monkeypatch, field, value):
    read = protocol.read

    def altered(path):
        data = read(path)
        if path.name == "freeze.json":
            data[field] = value
        return data

    monkeypatch.setattr(protocol, "read", altered)
    with pytest.raises(ValueError, match="changed"):
        protocol.verify()
