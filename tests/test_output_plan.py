"""Synthetic plaintext export and offline destination checks."""

import json
import tarfile
from pathlib import Path

import pytest

from ctfd_scrawl import archiver
from ctfd_scrawl.__main__ import main
from ctfd_scrawl.output_plan import preview_output


def test_preview_and_conflict_have_no_side_effects(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    args = ["--preview-output", str(tmp_path), "--folder", "sample", "--json"]
    assert main(args) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["ok"] and plan["index"] == "sample/README.md"
    assert list(tmp_path.iterdir()) == []
    index = tmp_path / plan["index"]
    index.parent.mkdir()
    index.write_text("keep", encoding="utf-8")
    assert main(args) == 1
    report = capsys.readouterr().out
    assert str(tmp_path) not in report
    assert json.loads(report)["conflicts"] == ["sample", "sample/README.md"]
    assert index.read_text(encoding="utf-8") == "keep"


def test_bad_parent_or_symlink_is_rejected(tmp_path: Path) -> None:
    assert not preview_output(tmp_path / "missing", "sample")["ok"]
    assert not preview_output(tmp_path, " ")["ok"]
    (tmp_path / "link").symlink_to(tmp_path, target_is_directory=True)
    assert not preview_output(tmp_path, "link")["ok"]


def test_local_export_round_trip_and_interruption(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("Sample notes — café", encoding="utf-8")
    destination = tmp_path / "sample" / "notes.tar.gz"
    entries = [("notes.txt", source)]
    digest, size = archiver.create_deterministic_tar_gz(destination, entries)
    before = destination.read_bytes()
    assert len(before) == size and digest == archiver.sha256_file(destination)
    with tarfile.open(destination, "r:gz") as archive:
        notes = archive.extractfile("notes.txt")
        assert notes is not None and notes.read() == source.read_bytes()

    def interrupt(_path: Path) -> str:
        raise InterruptedError

    source.write_bytes(b"replacement")
    monkeypatch.setattr(archiver, "sha256_file", interrupt)
    with pytest.raises(InterruptedError):
        archiver.create_deterministic_tar_gz(destination, entries)
    assert destination.read_bytes() == before
    assert list(destination.parent.iterdir()) == [destination]


def test_destination_refuses_files_and_foreign_indexes(tmp_path: Path) -> None:
    target = tmp_path / "notes.txt"
    target.write_text("keep")
    assert preview_output(tmp_path, target.name)["code"] == "invalid_destination"
    folder = tmp_path / "Existing"
    folder.mkdir()
    (folder / "README.md").symlink_to(target)
    assert preview_output(tmp_path, folder.name)["code"] == "invalid_destination"
    assert target.read_text() == "keep"


def _sample_record(item: int):
    from ctfd_scrawl.models import ChallengeRecord

    return ChallengeRecord(item, f"Sample{item}", "General", 0, "standard", None, False, "Demo", None)


def test_clean_export_restores_previous_folder_if_swap_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ctfd_scrawl.crawler import crawl_ctfd
    from ctfd_scrawl.ctfd_client import CTFdClient
    from ctfd_scrawl.models import CrawlConfig, SyncMode

    config = CrawlConfig("https://example.invalid", "Old", tmp_path, "local", SyncMode.OVERWRITE)
    original = tmp_path / "Old"
    original.mkdir()
    index = original / "README.md"
    index.write_text("keep")
    rename = Path.rename

    def interrupt(path, target):
        if path.name == "new":
            raise OSError("simulated rename failure")
        return rename(path, target)

    monkeypatch.setattr(Path, "rename", interrupt)
    monkeypatch.setattr(CTFdClient, "list_challenges", lambda self: [{"id": 1}])
    monkeypatch.setattr(CTFdClient, "get_challenge", lambda self, item, **_kw: _sample_record(item))
    with pytest.raises(OSError, match="simulated rename failure"):
        crawl_ctfd(config)
    assert index.read_text() == "keep" and list(tmp_path.iterdir()) == [original]


@pytest.mark.parametrize("failure", ["challenge", "attachment", "empty", "locked"])
def test_partial_clean_export_preserves_old_files_while_incremental_sync_keeps_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    from dataclasses import replace

    from ctfd_scrawl.crawler import crawl_ctfd
    from ctfd_scrawl.ctfd_client import CTFdClient, CTFdError, LockedChallengeError
    from ctfd_scrawl.models import CrawlConfig, SyncMode

    def get_item(_client, item, **_kw):
        if failure == "locked":
            raise LockedChallengeError("Excluded")
        if item == 1:
            return _sample_record(item)
        if failure == "challenge":
            raise CTFdError("Missing item")
        return replace(_sample_record(item), file_urls=("/files/sample.txt",))

    def reject_file(*_args):
        raise OSError("simulated write failure")

    items = [] if failure == "empty" else [{"id": 1}, {"id": 2}]
    monkeypatch.setattr(CTFdClient, "list_challenges", lambda self: items)
    monkeypatch.setattr(CTFdClient, "get_challenge", get_item)
    monkeypatch.setattr(CTFdClient, "download_file", reject_file)
    config = CrawlConfig("https://example.invalid", "Old", tmp_path, "local", SyncMode.OVERWRITE)
    original = tmp_path / "Old"
    original.mkdir()
    (original / "README.md").write_text("previous")
    (original / "notes.txt").write_text("private")
    with pytest.raises(CTFdError, match=r"Clean overwrite cancelled|Empty export"):
        crawl_ctfd(config)
    assert list(tmp_path.iterdir()) == [original]
    assert {f.name: f.read_text() for f in original.iterdir()} == {
        "README.md": "previous",
        "notes.txt": "private",
    }
    if failure in ("challenge", "attachment"):
        summary = crawl_ctfd(replace(config, sync_mode=SyncMode.INCREMENTAL))
        assert summary.warnings and summary.challenges_archived >= 1
        assert (original / "general/Sample1/README.md").is_file()
        assert (original / "notes.txt").read_text() == "private"
