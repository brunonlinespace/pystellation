from __future__ import annotations

import math


def wheel_intent(
    pixel_x: int,
    pixel_y: int,
    angle_y: int,
    control: bool = False,
    is_touchpad: bool = False,
) -> str:
    """Classify wheel input without importing Qt.

    High-resolution pixel deltas are treated as touchpad scrolling. A normal
    two-finger scroll pans the scene; Ctrl-modified high-resolution scrolling
    is accepted as a pinch-zoom fallback for platforms that encode pinch that
    way. Discrete angle-only input remains mouse-wheel zoom.
    """
    if pixel_x or pixel_y or is_touchpad:
        if control and (pixel_y or angle_y):
            return "zoom"
        if pixel_x or pixel_y or angle_y:
            return "pan"
    if angle_y:
        return "zoom"
    return "none"


def trackpad_zoom_factor(delta_y: float) -> float:
    return max(0.75, min(1.33, math.exp(float(delta_y) * 0.0025)))


def mouse_wheel_zoom_factor(angle_y: int) -> float:
    if not angle_y:
        return 1.0
    return max(0.75, min(1.33, math.exp((float(angle_y) / 120.0) * math.log(1.12))))
