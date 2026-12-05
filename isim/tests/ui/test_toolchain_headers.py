"""`isim build` like Xcode, on tests/fixtures/SwiftHeaders: every Swift target emits its generated Objective-C header
(<Module>-Swift.h in DerivedSources), a Swift-only static library too; XcodeGen's "Copy Swift Objective-C Interface
Header" phase copies it with ditto (isim's own, first on script phases' PATH) to include/<Module>/, where an Objective-C
app imports it and calls the Swift code. SWIFT_OBJC_INTERFACE_HEADER_DIR moves the header (then that phase's input is
missing, as with Xcode). The app's generated Info.plist has the keys Xcode 26.3 writes that are true of an isim build
(CFBundleDevelopmentRegion from the project's development region, LSRequiresIPhoneOS, DTPlatformName, the generated scene
manifest and launch screen), none of Apple's SDK, Xcode or build-machine keys, and PkgInfo is "APPL????"."""
import os
import plistlib
import shutil
import subprocess

from isimtest import ISIM, ROOT

FIX = ROOT / "tests/fixtures"


def isim(cwd, *args):
    p = subprocess.run([str(ISIM), *map(str, args)], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       errors="replace", timeout=900)
    return p.returncode, p.stdout


def test_swift_header_of_static_library(device_data, tmp_path):
    src = tmp_path / "SwiftHeaders"
    shutil.copytree(FIX / "SwiftHeaders", src)
    out = tmp_path / "build"
    rc, log = isim(src, "build", "-project", "SwiftHeaders.xcodeproj", "-target", "SwiftHeaders", "-o", out)
    assert rc == 0, log[-3000:]
    derived = out / "obj/SwiftLib/DerivedSources/SwiftLib-Swift.h"
    installed = out / "include/SwiftLib/SwiftLib-Swift.h"
    assert derived.is_file() and "SLGreeter" in derived.read_text(), "the static library's generated header"
    assert 'script phase "Copy Swift Objective-C Interface Header" (first build)' in log
    assert installed.read_text() == derived.read_text(), "copied by the phase's ditto"
    app = out / "SwiftHeaders.app"
    info = plistlib.loads((app / "Info.plist").read_bytes())
    assert info["CFBundleDevelopmentRegion"] == "fr", "DEVELOPMENT_LANGUAGE: the project's developmentRegion"
    assert info["LSRequiresIPhoneOS"] is True and info["DTPlatformName"] == "iphonesimulator"
    assert info["UIApplicationSceneManifest"] == {"UIApplicationSupportsMultipleScenes": True, "UISceneConfigurations": {}}
    assert info["UILaunchScreen"] == {"UILaunchScreen": {}}
    assert (info["CFBundleShortVersionString"], info["CFBundleVersion"], info["CFBundleDisplayName"]) == ("1.0", "3", "Swift Headers")
    for key in ("DTXcode", "DTXcodeBuild", "DTSDKName", "DTSDKBuild", "DTPlatformVersion", "DTPlatformBuild", "DTCompiler",
                "BuildMachineOSBuild", "CFBundleLocalizations"):
        assert key not in info, f"{key}: not written by isim build"
    assert (app / "PkgInfo").read_bytes() == b"APPL????"
    # the app (no window: it logs and is quit by the script) calls the library's Swift code from Objective-C
    run = subprocess.run([str(ISIM), "run", str(app)], env=dict(os.environ, ISIM_DATA=str(device_data), ISIM_HEADLESS="1",
                         ISIM_SCRIPT="wait 1; quit"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
    assert "SwiftHeaders: Hello, Objective-C, from Swift" in run.stdout, run.stdout[-2000:]

    # the header elsewhere: the phase's input (in DerivedSources) is missing, and the build says so
    elsewhere = tmp_path / "generated"
    rc, log = isim(src, "build", "-project", "SwiftHeaders.xcodeproj", "-target", "SwiftLib", "-o", tmp_path / "build2",
                   f"SWIFT_OBJC_INTERFACE_HEADER_DIR={elsewhere}")
    assert rc != 0 and (elsewhere / "SwiftLib-Swift.h").is_file(), log[-2000:]
    assert "Build input file cannot be found" in log and "DerivedSources/SwiftLib-Swift.h" in log, log[-2000:]
