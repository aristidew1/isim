"""Bundles and app containers (BundleTest.app): Core Foundation's localization lookups (global resources first, so a
bundle made from <app>/fr.lproj finds its French tables; plural rules of the table's language; LocalizedStringResource's
locale; localizations are the .lproj folders), CFBundleNumericVersion in the info dictionary, and the app's containers
as Apple's Simulator lays them out: the app runs from Containers/Bundle/Application/<UUID>/, its data is in
Containers/Data/Application/<UUID>/ (CFFIXED_USER_HOME, TMPDIR), the UUIDs stay the same for the app on the device, and
the data of isim 0.36's layout (Containers/<bundle id>) moves there."""
import os
import plistlib
import re
import subprocess

import pytest
from isimtest import ISIM, ROOT, need_apps, selftest

BUNDLE_ID = "dev.kolabs.isim.bundle-test"
RUNTIME = ROOT / "out" / "bin" / "isim-runtime"
UUID = r"[0-9A-F]{8}-[0-9A-F]{4}-5[0-9A-F]{3}-[89AB][0-9A-F]{3}-[0-9A-F]{12}"


def container(data, cls, bundle_id=BUNDLE_ID):
    p = subprocess.run([str(RUNTIME), "--container", cls, bundle_id], env=dict(os.environ, ISIM_DATA=str(data)),
                       capture_output=True, text=True, check=True)
    return p.stdout.strip()


@pytest.mark.os_matrix
def test_bundles(device_data, ios):
    need_apps("BundleTest")
    r = selftest("BundleTest", data=device_data, os_version=ios[0])
    m = re.search(r"^container data=(\S+) bundle=(\S+)$", r.output, re.M)
    assert m, r.output[-2000:]
    data, bundle = m.groups()
    assert data == container(device_data, "Data/Application"), "the runtime and the app agree on the data container"
    assert bundle == container(device_data, "Bundle/Application") + "/BundleTest.app"
    assert re.fullmatch(re.escape(str(device_data)) + "/Containers/Data/Application/" + UUID, data), data
    # the same containers on the next run (stable UUIDs per app and device)
    r2 = selftest("BundleTest", data=device_data, os_version=ios[0])
    assert f"container data={data} bundle={bundle}" in r2.output


def test_old_layout_moves(device_data):
    """isim 0.36 kept an app's data in Containers/<bundle id>: the app finds it in its data container"""
    need_apps("BundleTest")
    old = device_data / "Containers" / BUNDLE_ID / "Documents"
    old.mkdir(parents=True)
    (old / "kept.txt").write_text("from isim 0.36\n")
    r = selftest("BundleTest", data=device_data, env={"BUNDLETEST_EXPECT_FILE": "Documents/kept.txt"})
    assert "PASS  data of the old layout moved to the container (Documents/kept.txt)" in r.output, r.output[-2000:]
    assert not (device_data / "Containers" / BUNDLE_ID).exists()
    assert (device_data / "Containers/Data/Application").is_dir()


def test_container_command(tmp_path):
    """isim-runtime --container: one UUID per class, bundle identifier and device (the UDID in the device data)"""
    a, b = tmp_path / "a", tmp_path / "b"
    d1, b1 = container(a, "Data/Application"), container(a, "Bundle/Application")
    assert d1 != container(a, "Data/Application", "dev.kolabs.other") and os.path.basename(d1) != os.path.basename(b1)
    assert d1 == container(a, "Data/Application"), "stable"
    assert os.path.basename(d1) != os.path.basename(container(b, "Data/Application")), "another device, another UUID"
    assert not os.path.exists(d1), "a path only: the container is made when the app runs or is installed"
    p = subprocess.run([str(RUNTIME), "--container", "Data/Application", BUNDLE_ID, "--create"],
                       env=dict(os.environ, ISIM_DATA=str(a)), capture_output=True, text=True, check=True)
    meta = plistlib.loads((tmp_path / "a" / d1 / ".com.apple.mobile_container_manager.metadata.plist").read_bytes())
    assert p.stdout.strip() == d1 and meta == {"MCMMetadataIdentifier": BUNDLE_ID, "MCMMetadataUUID": os.path.basename(d1)}
    bad = subprocess.run([str(RUNTIME), "--container", "Data/Other", BUNDLE_ID], env=dict(os.environ, ISIM_DATA=str(a)),
                         capture_output=True, text=True)
    assert bad.returncode == 2 and "classes:" in bad.stderr


def test_install_layout(device_data):
    """isim install copies the app into its bundle container; Applications/ links to it; uninstall removes both
    containers"""
    need_apps("BundleTest")
    env = dict(os.environ, ISIM_DATA=str(device_data))
    app = ROOT / "out/apps/BundleTest.app"
    p = subprocess.run([str(ISIM), "install", str(app)], env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    installed = container(device_data, "Bundle/Application") + "/BundleTest.app"
    assert p.stdout.strip().endswith(f"-> {installed}") and os.path.isfile(installed + "/BundleTest")
    entry = device_data / "Applications/BundleTest.app"
    assert entry.is_symlink() and os.readlink(entry) == installed
    data = container(device_data, "Data/Application")
    os.makedirs(data + "/Documents")
    p = subprocess.run([str(ISIM), "uninstall", BUNDLE_ID], env=env, capture_output=True, text=True)
    assert p.returncode == 0 and f"uninstalled {BUNDLE_ID}" in p.stdout, p.stdout + p.stderr
    assert not os.path.lexists(entry) and not os.path.exists(os.path.dirname(installed)) and not os.path.exists(data)
