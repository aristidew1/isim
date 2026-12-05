"""Foundation's newer format styles (issue #352): URL.FormatStyle / ParseStrategy, URL.Template, Date.HTTPFormatStyle,
Calendar.RecurrenceRule; locale-dependent formatting on the host's ICU (Apple's values from orchard's reference run)."""
from isimtest import need_apps, selftest


def test_swift_formatstyles(device_data):
    need_apps("SwiftFormatStylesTest")
    selftest("SwiftFormatStylesTest", data=device_data, executable=True)
