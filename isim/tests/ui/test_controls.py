"""UIKit controls (HelloControls): UISlider drag, UIStepper, UISegmentedControl, UIPageControl, UISwitch,
UIActivityIndicatorView, and a UIButton pop-up UIMenu (inline section, checkmark, destructive item).
Port of tests/ui/controls.sh."""
import pytest


@pytest.mark.os_matrix
def test_controls(launch, ios):
    app = launch("HelloControls")
    app.wait_for(id="stepper")
    app.drag(117, 180, 300, 180, 0.3)
    app.wait_log(r"changed slider")
    app.wait_log(r"slider=(7[5-9]|8[0-9])")                            # UISlider follows a thumb drag
    app.tap_id("stepper")
    app.wait_log(r"stepper=3")                                         # UIStepper increments
    app.tap(201, 272)
    app.wait_log(r"segment=1")                                         # UISegmentedControl selects
    app.tap(300, 403)
    app.wait_log(r"page=2")                                            # UIPageControl advances
    app.tap_id("toggle")
    app.wait_log(r"switch=false")                                      # UISwitch toggles
    app.tap_id("menu-button")
    menu = app.wait_view(r"id=isim-menu")
    assert "id=menu-Name" in menu and "id=menu-Delete All" in menu, "UIMenu shows title, items, checkmark"
    app.screenshot("menu")
    app.tap_id("menu-Date")
    app.wait_log(r"menu: Date")                                        # menu action runs
    app.wait_view(r"text=Sort: Date")
    assert app.quit() == 0, "exits cleanly"


def major(ios):
    return int(str(ios[0] or "18").split(".")[0])


@pytest.mark.os_matrix
def test_control_metrics(launch, ios):
    """The controls' sizes, UIView's defaults and the semantic colours, against UIKit on Apple's iOS 18.6 simulator
    (iPhone 16 Pro: ProbeKit's uikit.intrinsic.*, uikit.view.defaults, uikit.device and uikit.color.* keys). iOS 17
    keeps the iOS 18 controls (the same design); iOS 26's are not measured and keep isim's own."""
    app = launch("HelloControls")
    m = app.wait_log(r"^metrics: .*$").group(0)
    c = app.wait_log(r"^colors: .*$").group(0)
    v = major(ios)
    glass = v >= 26
    # the 51-pt switch lays out by a 49-pt alignment rect (its trailing 2 pt outside)
    assert ("switch 63x28 frame 63x28 trailing 0.0" if glass else "switch 49x31 frame 51x31 trailing 2.0") in m, m
    assert ("segmented-height 32.0" if glass else "segmented-height 31.0") in m, m
    assert ("slider-height 31.0" if glass else "slider-height 33.0") in m, m
    if not glass:
        assert "pages5 108.333x25.6667" in m, m                         # 8-pt dots every 53/3 pt, 10 pt at the ends
    assert "compact-picker -1x-1" in m, "a compact date picker has no intrinsic size (internal constraints size it)"
    assert ("large-insets 7.0,12.0" if glass else "large-insets 15.0,20.0") in m, m
    assert "view-opaque true" in m, "UIView.isOpaque defaults to true"
    assert ("corner continuous" if v >= 18 else "corner circular") in m, "a view's layer rounds continuously (iOS 18)"
    assert "orientation 0" in m, "UIDevice.orientation is unknown until orientation notifications are on"
    # 8-bit alphas (76/255, 45/255, 40/255), dark link 9/132/255, the elevated dark backgrounds, Increase Contrast
    assert "tertiary 60,60,67,0.2980 quaternary 60,60,67,0.1765 235,235,245,0.1569" in c, c
    assert "link-dark 9,132,255,1.0000" in c and "elevated 28,28,30,1.0000 44,44,46,1.0000" in c, c
    assert "contrast 60,60,67,0.8000" in c, c
    assert app.quit() == 0
