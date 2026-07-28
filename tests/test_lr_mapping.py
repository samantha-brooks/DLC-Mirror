from dlc_mirror.lr_mapping import TAG, _core_swap, mapping_dict, propose_mapping, propose_one

# Real bodypart list from a raw DLC output in this workspace
# (Genotypes-test/Genotypes/2913DLC_resnet50_Horse_SkeletonMay17shuffle1_1030000.csv)
REAL_BODYPARTS = [
    "rightFhoof", "rightHhoof", "righthock", "rightFfetlock", "rightHfetlock",
    "rightknee", "handlerRfoot", "handlerRknee", "nostril", "poll", "withers",
    "midback", "shoulder", "elbow", "croup", "hip", "stifle", "pointofbuttock",
    "leftFhoof", "leftHhoof", "lefthock", "leftFfetlock", "leftHfetlock",
    "leftknee", "handlerLfoot", "handlerLknee",
]

# Untagged (core) swaps — what the underlying rule detects, before the
# "LRcorrected_" audit-trail tag is applied for the public-facing mapping.
CORE_SWAPS = {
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
    for old, expected_core_new in CORE_SWAPS.items():
        assert rows[old].matched
        assert rows[old].proposed_new_name == TAG + expected_core_new


def test_midline_landmarks_left_unchanged():
    rows = {r.bodypart: r for r in propose_mapping(REAL_BODYPARTS)}
    for name in UNCHANGED:
        assert not rows[name].matched
        assert rows[name].proposed_new_name == name
        assert rows[name].rule == "unchanged"


def test_core_swap_is_its_own_inverse():
    for old, new in CORE_SWAPS.items():
        forward, _ = _core_swap(old)
        back, _ = _core_swap(forward)
        assert back == old


def test_matched_names_are_tagged_for_traceability():
    row = propose_one("leftFhoof")
    assert row.proposed_new_name == "LRcorrected_rightFhoof"
    assert row.proposed_new_name.startswith(TAG)


def test_unmatched_names_are_never_tagged():
    row = propose_one("nostril")
    assert row.proposed_new_name == "nostril"
    assert not row.proposed_new_name.startswith(TAG)


def test_case_preserved():
    assert propose_one("LeftFhoof").proposed_new_name == "LRcorrected_RightFhoof"
    assert propose_one("RIGHThock").proposed_new_name == "LRcorrected_LEFThock"


def test_bounded_two_letter_code():
    row = propose_one("LF_hoof")
    assert row.matched
    assert row.proposed_new_name == "LRcorrected_RF_hoof"
    row = propose_one("hoof_RH")
    assert row.matched
    assert row.proposed_new_name == "LRcorrected_hoof_LH"


def test_two_letter_code_does_not_false_positive():
    # "RLHF" is not a bounded LF/LH/RF/RH occurrence and has no left/right prefix
    row = propose_one("RLHF")
    assert not row.matched


def test_mapping_dict_only_includes_matched():
    rows = propose_mapping(["leftFhoof", "nostril"])
    d = mapping_dict(rows)
    assert d == {"leftFhoof": "LRcorrected_rightFhoof"}


def test_duplicates_collapsed_preserving_order():
    rows = propose_mapping(["leftFhoof", "leftFhoof", "leftFhoof", "nostril"])
    assert [r.bodypart for r in rows] == ["leftFhoof", "nostril"]
