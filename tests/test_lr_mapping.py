from dlc_mirror.lr_mapping import mapping_dict, propose_mapping, propose_one

# Real bodypart list from a raw DLC output in this workspace
# (Genotypes-test/Genotypes/2913DLC_resnet50_Horse_SkeletonMay17shuffle1_1030000.csv)
REAL_BODYPARTS = [
    "rightFhoof", "rightHhoof", "righthock", "rightFfetlock", "rightHfetlock",
    "rightknee", "handlerRfoot", "handlerRknee", "nostril", "poll", "withers",
    "midback", "shoulder", "elbow", "croup", "hip", "stifle", "pointofbuttock",
    "leftFhoof", "leftHhoof", "lefthock", "leftFfetlock", "leftHfetlock",
    "leftknee", "handlerLfoot", "handlerLknee",
]

EXPECTED_SWAPS = {
    "rightFhoof": "leftFhoof",
    "rightHhoof": "leftHhoof",
    "righthock": "lefthock",
    "rightFfetlock": "leftFfetlock",
    "rightHfetlock": "leftHfetlock",
    "rightknee": "leftknee",
    "handlerRfoot": "handlerLfoot",
    "handlerRknee": "handlerLknee",
    "leftFhoof": "rightFhoof",
    "leftHhoof": "rightHhoof",
    "lefthock": "righthock",
    "leftFfetlock": "rightFfetlock",
    "leftHfetlock": "rightHfetlock",
    "leftknee": "rightknee",
    "handlerLfoot": "handlerRfoot",
    "handlerLknee": "handlerRknee",
}

UNCHANGED = {"nostril", "poll", "withers", "midback", "shoulder", "elbow", "croup", "hip", "stifle", "pointofbuttock"}


def test_real_bodyparts_swap_correctly():
    rows = {r.bodypart: r for r in propose_mapping(REAL_BODYPARTS)}
    for old, expected_new in EXPECTED_SWAPS.items():
        assert rows[old].matched
        assert rows[old].proposed_new_name == expected_new


def test_midline_landmarks_left_unchanged():
    rows = {r.bodypart: r for r in propose_mapping(REAL_BODYPARTS)}
    for name in UNCHANGED:
        assert not rows[name].matched
        assert rows[name].proposed_new_name == name
        assert rows[name].rule == "unchanged"


def test_swap_is_its_own_inverse():
    for old, new in EXPECTED_SWAPS.items():
        forward = propose_one(old).proposed_new_name
        back = propose_one(forward).proposed_new_name
        assert back == old


def test_case_preserved():
    assert propose_one("LeftFhoof").proposed_new_name == "RightFhoof"
    assert propose_one("RIGHThock").proposed_new_name == "LEFThock"


def test_bounded_two_letter_code():
    row = propose_one("LF_hoof")
    assert row.matched
    assert row.proposed_new_name == "RF_hoof"
    row = propose_one("hoof_RH")
    assert row.matched
    assert row.proposed_new_name == "hoof_LH"


def test_two_letter_code_does_not_false_positive():
    # "RLHF" is not a bounded LF/LH/RF/RH occurrence and has no left/right prefix
    row = propose_one("RLHF")
    assert not row.matched


def test_mapping_dict_only_includes_matched():
    rows = propose_mapping(["leftFhoof", "nostril"])
    d = mapping_dict(rows)
    assert d == {"leftFhoof": "rightFhoof"}


def test_duplicates_collapsed_preserving_order():
    rows = propose_mapping(["leftFhoof", "leftFhoof", "leftFhoof", "nostril"])
    assert [r.bodypart for r in rows] == ["leftFhoof", "nostril"]
