from photovideo_reductant.config import ExportOptions, get_profile


def test_slideshow_profile_defaults_to_noah_friendly_threshold():
    profile = get_profile("slideshow")

    assert profile.name == "slideshow"
    assert profile.scene_threshold == 0.02
    assert profile.min_gap_frames == 1
    assert profile.dedupe_window_frames == 3


def test_auto_profile_is_conservative_for_general_use():
    profile = get_profile("auto")

    assert profile.scene_threshold == 0.02
    assert profile.extra_candidates is True


def test_export_options_reject_unsupported_format():
    try:
        ExportOptions(image_format="webp")
    except ValueError as exc:
        assert "image_format" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
