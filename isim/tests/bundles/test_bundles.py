"""Bundles (BundleTest.app): Core Foundation's localization lookups (global resources first, so a bundle made from
<app>/fr.lproj finds its French tables; plural rules of the table's language; LocalizedStringResource's locale;
localizations are the .lproj folders), and CFBundleNumericVersion in the info dictionary."""
import pytest
from isimtest import need_apps, selftest


@pytest.mark.os_matrix
def test_bundles(device_data, ios):
    need_apps("BundleTest")
    selftest("BundleTest", data=device_data, os_version=ios[0])
