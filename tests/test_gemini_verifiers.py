import pytest


@pytest.mark.parametrize(
    "module", ["scripts.verify_gemini_live_text", "scripts.verify_gemini_backend"]
)
def test_provider_verifiers_do_nothing_without_explicit_flags(
    module, monkeypatch, capsys
):
    import importlib

    verifier = importlib.import_module(module)
    monkeypatch.setattr("sys.argv", [module])
    assert verifier.main() == 0
    assert "NOT RUN" in capsys.readouterr().out
