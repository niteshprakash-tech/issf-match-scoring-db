from pathlib import Path

from issf_db.cli import main

DATA = str(Path(__file__).resolve().parents[1] / "data")


def test_cli_end_to_end(tmp_path, capsys):
    db = str(tmp_path / "t.db")
    main(["--db", db, "load", "--data", DATA])
    main(["--db", db, "ranking", "RX-AP", "AP60M"])
    main(["--db", db, "final", "RX-AR", "AR60W"])
    main(["--db", db, "gaps"])
    out = capsys.readouterr().out
    assert "loaded 15 qualification entries" in out
    assert "inner tens" in out and "series 5" in out
    assert "shoot-off 9.7" in out
    assert "587.8" in out and "625.5" in out and "37.7" in out
