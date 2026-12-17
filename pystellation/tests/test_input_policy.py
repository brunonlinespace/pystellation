from pystellation.input_policy import mouse_wheel_zoom_factor, trackpad_zoom_factor, wheel_intent


def test_touchpad_scroll_pans_instead_of_zooming():
    assert wheel_intent(0, -24, 0) == "pan"
    assert wheel_intent(16, 0, 0) == "pan"


def test_touchpad_ctrl_scroll_can_fallback_to_pinch_zoom():
    assert wheel_intent(0, 24, 0, control=True) == "zoom"


def test_angle_only_touchpad_scroll_still_pans():
    assert wheel_intent(0, 0, -120, is_touchpad=True) == "pan"


def test_discrete_mouse_wheel_still_zooms():
    assert wheel_intent(0, 0, 120) == "zoom"
    assert mouse_wheel_zoom_factor(120) > 1.0
    assert mouse_wheel_zoom_factor(-120) < 1.0


def test_trackpad_zoom_factor_is_smooth_and_bounded():
    assert 1.0 < trackpad_zoom_factor(20) <= 1.33
    assert 0.75 <= trackpad_zoom_factor(-20) < 1.0
    assert trackpad_zoom_factor(10000) == 1.33
    assert trackpad_zoom_factor(-10000) == 0.75
