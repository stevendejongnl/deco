import pytest

from deco import config
from deco.errors import DecoError


def test_load_reads_the_file_and_hides_the_password(tmp_path):
    path = tmp_path / ".env"
    path.write_text("DECO_HOST=router\nDECO_PASSWORD='secret'\nOTHER=x\n")
    loaded = config.load({"DECO_TPLINK_EMAIL": "user@example.com"}, path)
    assert (loaded.host, loaded.password) == ("router", "secret")
    assert "secret" not in repr(loaded)


def test_load_names_missing_settings(tmp_path):
    with pytest.raises(DecoError, match="DECO_PASSWORD"):
        config.load({"DECO_HOST": "router"}, tmp_path / "none")
