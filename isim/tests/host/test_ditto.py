"""isim's ditto (tools/ditto.py), the macOS tool `isim build` puts on script phases' PATH: copies as ditto does (a
folder's contents merged into the destination, parents made, links and hard links kept, modes and times kept), PKZip
archives made and unpacked (-c -k, --keepParent, -x -k), and options it cannot honour refused with a message."""
import os
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DITTO = ROOT / "tools" / "ditto.py"


def ditto(*args, cwd):
    return subprocess.run([sys.executable, str(DITTO), *map(str, args)], cwd=cwd, capture_output=True, text=True)


def tree(tmp_path):
    src = tmp_path / "src"
    (src / "a/b").mkdir(parents=True)
    (src / "a/b/f.txt").write_text("hi\n")
    os.symlink("b/f.txt", src / "a/link")
    (src / "top").write_text("x\n")
    os.chmod(src / "top", 0o640)
    os.link(src / "top", src / "hard")
    os.utime(src / "top", (1577934245, 1577934245))
    return src


def test_copy_file_and_folder(tmp_path):
    src = tree(tmp_path)
    r = ditto("src/top", "out/deep/copy.txt", cwd=tmp_path)            # a file: parents made
    assert r.returncode == 0, r.stderr
    copy = tmp_path / "out/deep/copy.txt"
    assert copy.read_text() == "x\n" and stat.S_IMODE(copy.stat().st_mode) == 0o640 and int(copy.stat().st_mtime) == 1577934245
    (tmp_path / "dst").mkdir()
    (tmp_path / "dst/old.txt").write_text("kept")
    r = ditto("-V", "src", "dst", cwd=tmp_path)                         # a folder: its contents merged
    assert r.returncode == 0 and "copying file ./a/b/f.txt" in r.stderr, r.stderr
    dst = tmp_path / "dst"
    assert (dst / "old.txt").read_text() == "kept" and (dst / "a/b/f.txt").read_text() == "hi\n"
    assert os.readlink(dst / "a/link") == "b/f.txt", "links stay links"
    assert (dst / "top").stat().st_ino == (dst / "hard").stat().st_ino, "hard links stay hard links"
    r = ditto("src/top", "src/a", "dst2", cwd=tmp_path)                 # several sources: into the folder
    assert r.returncode == 0 and (tmp_path / "dst2/top").is_file() and (tmp_path / "dst2/b/f.txt").is_file()
    r = ditto("src/top", "dst", cwd=tmp_path)                           # a file into an existing folder
    assert r.returncode == 0 and (tmp_path / "dst/top").read_text() == "x\n"


def test_swift_header_phase(tmp_path):
    """XcodeGen's "Copy Swift Objective-C Interface Header": ditto "${SCRIPT_INPUT_FILE_0}" "${SCRIPT_OUTPUT_FILE_0}" """
    (tmp_path / "DerivedSources").mkdir()
    (tmp_path / "DerivedSources/Lib-Swift.h").write_text("// generated\n")
    r = ditto(tmp_path / "DerivedSources/Lib-Swift.h", tmp_path / "Products/include/Lib/Lib-Swift.h", cwd=tmp_path)
    assert r.returncode == 0 and (tmp_path / "Products/include/Lib/Lib-Swift.h").read_text() == "// generated\n"


def test_zip_archives(tmp_path):
    tree(tmp_path)
    r = ditto("-c", "-k", "--sequesterRsrc", "--keepParent", "src", "src.zip", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    with zipfile.ZipFile(tmp_path / "src.zip") as z:
        names = z.namelist()
        assert "src/a/b/f.txt" in names and "src/" in names and not any("__MACOSX" in n for n in names)
        link = z.getinfo("src/a/link")
        assert stat.S_ISLNK(link.external_attr >> 16) and z.read(link) == b"b/f.txt"
    r = ditto("-ck", "src", "contents.zip", cwd=tmp_path)               # without --keepParent: the folder's contents
    with zipfile.ZipFile(tmp_path / "contents.zip") as z:
        assert "a/b/f.txt" in z.namelist() and "src/" not in z.namelist()
    r = ditto("-x", "-k", "src.zip", "ex", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "ex/src/a/b/f.txt").read_text() == "hi\n" and os.readlink(tmp_path / "ex/src/a/link") == "b/f.txt"
    assert stat.S_IMODE((tmp_path / "ex/src/top").stat().st_mode) == 0o640
    # a Mac's zip with AppleDouble entries: extracted, the __MACOSX entries named as not applied
    with zipfile.ZipFile(tmp_path / "mac.zip", "w") as z:
        z.writestr("doc.txt", "text")
        z.writestr("__MACOSX/._doc.txt", b"\x00\x05\x16\x07")
    r = ditto("-x", "-k", "mac.zip", "mac", cwd=tmp_path)
    assert r.returncode == 0 and (tmp_path / "mac/doc.txt").read_text() == "text" and not (tmp_path / "mac/__MACOSX").exists()
    assert "1 __MACOSX entries" in r.stderr


def test_refused_options(tmp_path):
    tree(tmp_path)
    for args, why in ((["-c", "src", "a.cpio"], "CPIO archives are not supported"), (["-c", "-z", "src", "a.cpgz"], "CPIO"),
                      (["--arch", "x86_64", "src", "d"], "--arch"), (["--bom", "b.bom", "src", "d"], "--bom"),
                      (["--hfsCompression", "src", "d"], "HFS+"), (["--frobnicate", "src", "d"], "unrecognized option")):
        r = ditto(*args, cwd=tmp_path)
        assert r.returncode != 0 and why in r.stderr, (args, r.stderr)
    assert not (tmp_path / "d").exists()
    r = ditto("--norsrc", "--noextattr", "--noacl", "--noqtn", "src", "plain", cwd=tmp_path)   # nothing to act on: accepted
    assert r.returncode == 0 and (tmp_path / "plain/a/b/f.txt").is_file()
    r = ditto("missing", "x", cwd=tmp_path)
    assert r.returncode == 1 and "missing: No such file or directory" in r.stderr
