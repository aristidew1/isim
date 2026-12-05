"""A fixed status-bar time (ISIM_STATUS_TIME), like `xcrun simctl status_bar override --time 9:41`: the status bar's
clock no longer depends on the time of day, so screenshots of it compare exactly."""
from PIL import ImageChops


def clock_area(app):
    """The status bar's left ear, where the clock is drawn (points: the screenshot is in points)."""
    app.wait_still()
    img = app.screenshot().convert("RGB")
    return img.crop((0, 0, 140, 54))


def test_status_time_override(launch):
    # Two time zones 9 hours apart: the real clocks differ, the fixed time does not.
    a = clock_area(launch("HelloCounter", env={"ISIM_STATUS_TIME": "9:41", "TZ": "UTC"}))
    b = clock_area(launch("HelloCounter", env={"ISIM_STATUS_TIME": "9:41", "TZ": "Asia/Tokyo"}))
    c = clock_area(launch("HelloCounter", env={"ISIM_STATUS_TIME": "12:34", "TZ": "UTC"}))
    assert ImageChops.difference(a, b).getbbox() is None, "the same fixed time draws the same clock in any time zone"
    assert ImageChops.difference(a, c).getbbox() is not None, "another fixed time draws another clock"
