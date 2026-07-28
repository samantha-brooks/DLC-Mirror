import csv
from pathlib import Path

import pytest

from dlc_mirror import relabel
from dlc_mirror.mirror import MANIFEST_FIELDS


def _write_manifest(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def _write_raw_dlc_csv(path: Path, bodyparts: list[str]) -> None:
    scorer = "DLC_resnet50_test"
    header0 = ["scorer"] + [scorer] * (len(bodyparts) * 3)
    header1 = ["bodyparts"]
    header2 = ["coords"]
    for bp in bodyparts:
        header1 += [bp, bp, bp]
        header2 += ["x", "y", "likelihood"]
    data_row = ["0"] + ["1.0"] * (len(bodyparts) * 3)

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header0)
        writer.writerow(header1)
        writer.writerow(header2)
        writer.writerow(data_row)


def test_find_dlc_files_for_stem(tmp_path):
    (tmp_path / "horse1_mirroredDLC_resnet50_test.csv").write_text("x")
    (tmp_path / "horse2DLC_resnet50_test.csv").write_text("x")
    (tmp_path / "unrelated.csv").write_text("x")

    matches = relabel.find_dlc_files_for_stem(tmp_path, "horse1_mirrored")
    assert [p.name for p in matches] == ["horse1_mirroredDLC_resnet50_test.csv"]


def test_find_dlc_files_for_stem_excludes_own_output(tmp_path):
    """
    If apply() ever writes into the same folder it reads from, its own
    "_LRcorrected" output must not be picked up as a source file on a
    later run — otherwise it would double-relabel its own output.
    """
    (tmp_path / "horse1_mirroredDLC_resnet50_test.csv").write_text("x")
    (tmp_path / "horse1_mirroredDLC_resnet50_test_LRcorrected.csv").write_text("x")

    matches = relabel.find_dlc_files_for_stem(tmp_path, "horse1_mirrored")
    assert [p.name for p in matches] == ["horse1_mirroredDLC_resnet50_test.csv"]


def test_propose_then_apply_round_trip(tmp_path):
    manifest_path = tmp_path / "mirror_manifest.csv"
    dlc_folder = tmp_path / "dlc_out"
    dlc_folder.mkdir()
    output_folder = tmp_path / "relabeled"

    _write_manifest(manifest_path, [
        {"source_filename": "horse1.mp4", "output_filename": "horse1_mirrored.mp4", "mirrored": True},
        {"source_filename": "horse2.mp4", "output_filename": "horse2.mp4", "mirrored": False},
    ])

    bodyparts = ["leftFhoof", "rightFhoof", "handlerLfoot", "handlerRfoot", "nostril"]
    dlc_file = dlc_folder / "horse1_mirroredDLC_resnet50_test.csv"
    _write_raw_dlc_csv(dlc_file, bodyparts)

    mapping_path = tmp_path / "mapping.csv"
    rows = relabel.propose(manifest_path, dlc_folder, mapping_path)
    proposed = {r.bodypart: r.proposed_new_name for r in rows}
    assert proposed["leftFhoof"] == "LRcorrected_rightFhoof"
    assert proposed["handlerLfoot"] == "LRcorrected_handlerRfoot"
    assert proposed["nostril"] == "nostril"

    written = relabel.apply(manifest_path, dlc_folder, mapping_path, output_folder)
    assert len(written) == 1
    out_path = written[0]
    assert out_path.name == "horse1_mirroredDLC_resnet50_test_LRcorrected.csv"

    new_bodyparts = relabel.bodyparts_row(relabel._read_raw(out_path))
    expected_unique = [
        "LRcorrected_rightFhoof", "LRcorrected_leftFhoof",
        "LRcorrected_handlerRfoot", "LRcorrected_handlerLfoot", "nostril",
    ]
    assert new_bodyparts == [bp for bp in expected_unique for _ in range(3)]


def test_apply_respects_hand_edited_mapping(tmp_path):
    manifest_path = tmp_path / "mirror_manifest.csv"
    dlc_folder = tmp_path / "dlc_out"
    dlc_folder.mkdir()
    output_folder = tmp_path / "relabeled"

    _write_manifest(manifest_path, [
        {"source_filename": "horse1.mp4", "output_filename": "horse1_mirrored.mp4", "mirrored": True},
    ])
    bodyparts = ["leftFhoof", "weirdname"]
    dlc_file = dlc_folder / "horse1_mirroredDLC_resnet50_test.csv"
    _write_raw_dlc_csv(dlc_file, bodyparts)

    mapping_path = tmp_path / "mapping.csv"
    relabel.propose(manifest_path, dlc_folder, mapping_path)

    # Hand-edit: force "weirdname" -> "weirdname_R" by flipping matched to True
    with open(mapping_path, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row["bodypart"] == "weirdname":
            row["proposed_new_name"] = "weirdname_R"
            row["matched"] = "True"
    with open(mapping_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["bodypart", "proposed_new_name", "rule", "matched"])
        writer.writeheader()
        writer.writerows(rows)

    written = relabel.apply(manifest_path, dlc_folder, mapping_path, output_folder)
    new_bodyparts = relabel.bodyparts_row(relabel._read_raw(written[0]))
    expected_unique = ["LRcorrected_rightFhoof", "weirdname_R"]
    assert new_bodyparts == [bp for bp in expected_unique for _ in range(3)]


def test_propose_missing_manifest_raises(tmp_path):
    dlc_folder = tmp_path / "dlc_out"
    dlc_folder.mkdir()

    with pytest.raises(FileNotFoundError, match="Manifest not found"):
        relabel.propose(tmp_path / "no_such_manifest.csv", dlc_folder, tmp_path / "mapping.csv")


def test_propose_missing_dlc_folder_raises(tmp_path):
    manifest_path = tmp_path / "mirror_manifest.csv"
    _write_manifest(manifest_path, [
        {"source_filename": "horse1.mp4", "output_filename": "horse1_mirrored.mp4", "mirrored": True},
    ])

    with pytest.raises(FileNotFoundError, match="DLC output folder does not exist"):
        relabel.propose(manifest_path, tmp_path / "no_such_folder", tmp_path / "mapping.csv")


def test_apply_missing_mapping_raises(tmp_path):
    manifest_path = tmp_path / "mirror_manifest.csv"
    dlc_folder = tmp_path / "dlc_out"
    dlc_folder.mkdir()
    _write_manifest(manifest_path, [
        {"source_filename": "horse1.mp4", "output_filename": "horse1_mirrored.mp4", "mirrored": True},
    ])

    with pytest.raises(FileNotFoundError, match="Mapping file not found"):
        relabel.apply(manifest_path, dlc_folder, tmp_path / "no_such_mapping.csv", tmp_path / "relabeled")


def test_cli_propose_defaults_manifest_and_mapping_to_dlc_folder(tmp_path, monkeypatch):
    """
    Regression test: --manifest and --mapping-out used to default relative to
    the current working directory, so 'propose' silently failed to find a
    manifest sitting right next to the DLC output, and wrote mapping.csv into
    whatever folder the command happened to be run from. Both should now
    default to living inside --dlc-folder.
    """
    dlc_folder = tmp_path / "dlc_out"
    dlc_folder.mkdir()

    _write_manifest(dlc_folder / "mirror_manifest.csv", [
        {"source_filename": "horse1.mp4", "output_filename": "horse1_mirrored.mp4", "mirrored": True},
    ])
    _write_raw_dlc_csv(dlc_folder / "horse1_mirroredDLC_resnet50_test.csv", ["leftFhoof", "nostril"])

    unrelated_cwd = tmp_path / "somewhere_else"
    unrelated_cwd.mkdir()
    monkeypatch.chdir(unrelated_cwd)
    monkeypatch.setattr(
        "sys.argv",
        ["dlc_mirror", "propose", "--dlc-folder", str(dlc_folder)],
    )

    relabel.main()

    assert (dlc_folder / "mapping.csv").exists()
    assert not (unrelated_cwd / "mapping.csv").exists()


def test_apply_writing_into_dlc_folder_is_safe_to_rerun(tmp_path):
    """
    Regression test: --output now defaults to --dlc-folder, so relabeled
    files land right next to the source DLC output. Running apply() a
    second time against that same folder must not pick up its own
    "_LRcorrected" output as a new source file to relabel.
    """
    manifest_path = tmp_path / "mirror_manifest.csv"
    dlc_folder = tmp_path / "dlc_out"
    dlc_folder.mkdir()

    _write_manifest(manifest_path, [
        {"source_filename": "horse1.mp4", "output_filename": "horse1_mirrored.mp4", "mirrored": True},
    ])
    _write_raw_dlc_csv(dlc_folder / "horse1_mirroredDLC_resnet50_test.csv", ["leftFhoof", "nostril"])

    mapping_path = tmp_path / "mapping.csv"
    relabel.propose(manifest_path, dlc_folder, mapping_path)

    written_1 = relabel.apply(manifest_path, dlc_folder, mapping_path, dlc_folder)
    assert len(written_1) == 1

    written_2 = relabel.apply(manifest_path, dlc_folder, mapping_path, dlc_folder)
    assert len(written_2) == 1
    assert written_2 == written_1


def test_cli_apply_defaults_output_to_dlc_folder(tmp_path, monkeypatch):
    dlc_folder = tmp_path / "dlc_out"
    dlc_folder.mkdir()

    _write_manifest(dlc_folder / "mirror_manifest.csv", [
        {"source_filename": "horse1.mp4", "output_filename": "horse1_mirrored.mp4", "mirrored": True},
    ])
    _write_raw_dlc_csv(dlc_folder / "horse1_mirroredDLC_resnet50_test.csv", ["leftFhoof", "nostril"])

    mapping_path = dlc_folder / "mapping.csv"
    relabel.propose(dlc_folder / "mirror_manifest.csv", dlc_folder, mapping_path)

    unrelated_cwd = tmp_path / "somewhere_else"
    unrelated_cwd.mkdir()
    monkeypatch.chdir(unrelated_cwd)
    monkeypatch.setattr(
        "sys.argv",
        ["dlc_mirror", "apply", "--dlc-folder", str(dlc_folder), "--mapping", str(mapping_path)],
    )

    relabel.main()

    assert (dlc_folder / "horse1_mirroredDLC_resnet50_test_LRcorrected.csv").exists()
    assert not (unrelated_cwd / "horse1_mirroredDLC_resnet50_test_LRcorrected.csv").exists()
