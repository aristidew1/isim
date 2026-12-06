"""Source-level debugging with LLDB (docs/DEBUGGING.md).

`isim debug` runs a program built with debug info (Swift + C, the debug map's .o files) under LLDB with isim's support
(tools/isim_lldb.py reading the loader's image list, runtime/loader.c): breakpoints on Swift and C source lines stop
there, backtraces name the program's frames with their files and lines, and `frame variable` reads Swift and C
variables. `isim run --wait-for-debugger` and `isim debug --attach` do the same for an app that is already running.
LLDB is the Swift toolchain's (ISIM_LLDB names another one); the tests skip when it cannot run on this host."""
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

import pytest
from isimtest import ISIM

HERE = Path(__file__).parent
pytestmark = pytest.mark.slow


def line_of(name: str, tag: str) -> int:
    """the line marked `break: tag` in the source file"""
    for i, line in enumerate((HERE / name).read_text().splitlines(), 1):
        if f"break: {tag}" in line:
            return i
    raise AssertionError(f"no 'break: {tag}' in {name}")


def run(*cmd, cwd=None, env=None, timeout=300):
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, errors="replace", timeout=timeout)
    return p


@pytest.fixture(scope="module")
def program(tmp_path_factory):
    """DebugProbe: main.swift calling helper.c, compiled with -g (unoptimized) and linked by isim cc (ld64.lld keeps
    the debug map: N_OSO entries naming the .o files), with its Swift module's path in it (-add_ast_path, as Xcode's
    Debug builds and `isim build` link: LLDB imports the module for Swift expressions)"""
    d = tmp_path_factory.mktemp("debugger")
    module = d / "DebugProbe.swiftmodule"
    for cmd in ([ISIM, "cc", "-g", "-O0", "-c", HERE / "helper.c", "-o", d / "helper.o"],
                [ISIM, "swiftc", "-g", "-Onone", "-module-name", "DebugProbe", "-import-objc-header", HERE / "helper.h",
                 "-emit-module", "-emit-module-path", module, "-c", HERE / "main.swift", "-o", d / "main.o"],
                [ISIM, "cc", d / "main.o", d / "helper.o", "-o", d / "DebugProbe", f"-Wl,-add_ast_path,{module}"]):
        p = run(*cmd, cwd=d)
        assert p.returncode == 0, f"{' '.join(map(str, cmd))}\n{p.stdout}"
    return d / "DebugProbe"


def debug(program, data, *commands, attach=None, timeout=300):
    """isim debug -b -o CMD... (LLDB in batch mode): its output"""
    argv = [ISIM, "debug", "-b"]
    for c in commands:
        argv += ["-o", c]
    argv += ["--attach", str(attach)] if attach else [program]
    p = run(*argv, env=dict(os.environ, ISIM_DATA=str(data), ISIM_HEADLESS="1"), timeout=timeout)
    if p.returncode != 0 and "cannot run" in p.stdout and "isim debug:" in p.stdout:
        pytest.skip(p.stdout.strip().splitlines()[0])      # this host's LLDB does not start (a missing library)
    return p.stdout


def stops(out: str) -> list[str]:
    """the text LLDB printed at each stop (from a 'stop reason' line to the next command it echoes)"""
    return re.findall(r"stop reason = .*?(?=\n\(lldb\) |\Z)", out, re.S)


def replies(out: str) -> dict[str, list[str]]:
    """what LLDB printed for each command it echoed: {command: [output of each time it ran]}"""
    r = {}
    for block in out.split("(lldb) ")[1:]:
        cmd, _, text = block.partition("\n")
        r.setdefault(cmd.strip(), []).append(text)
    return r


def test_breakpoints_backtrace_variables(program, device_data):
    loop, helper, bump = line_of("main.swift", "loop"), line_of("helper.c", "helper"), line_of("main.swift", "bump")
    out = debug(program, device_data,
                f"breakpoint set -f main.swift -l {loop} -N loop", f"breakpoint set -f helper.c -l {helper} -N helper",
                f"breakpoint set -f main.swift -l {bump} -N bump",
                "run", "frame variable",                                 # compute's loop, first element
                "continue", "bt", "frame variable",                      # helper_scale (C), called from the loop
                "breakpoint disable loop helper",
                "continue", "frame variable", "v self.name", "v step",   # Counter.bump
                "continue")
    r = replies(out)
    # set before the app ran: isim's support loaded its images at launch, and each breakpoint resolved there once
    # (breakpoint 1 is isim's own, on the loader's notification)
    assert {"2", "3", "4"} <= set(re.findall(r"^1 location added to breakpoint (\d+)$", r["run"][0], re.M)), out
    # 1: the Swift loop, its first element
    assert re.search(rf"DebugProbe`compute\(values=4 values\) at main\.swift:{loop}", r["run"][0]), out
    fv = r["frame variable"]
    assert re.search(r"\(\[Int\]\) values = 4 values \{\s*\[0\] = 1\s*\[1\] = 2\s*\[2\] = 3\s*\[3\] = 4\s*\}", fv[0]), out
    assert "(Int) total = 0" in fv[0] and "(Int) v = 1" in fv[0], out
    # 2: the C function; the backtrace goes through the Swift caller and main into isim-runtime's loader
    bt = r["bt"][0]
    assert re.search(rf"frame #0: 0x[0-9a-f]+ DebugProbe`helper_scale\(value=1, factor=2\) at helper\.c:{helper}", bt), out
    assert re.search(rf"frame #1: 0x[0-9a-f]+ DebugProbe`compute\(values=4 values\) at main\.swift:{loop}", bt), out
    assert re.search(r"frame #2: 0x[0-9a-f]+ DebugProbe`main at main\.swift:\d+", bt), out
    assert re.search(r"frame #3: 0x[0-9a-f]+ isim-runtime`main", bt), out
    assert "(int) value = 1" in fv[1] and "(int) factor = 2" in fv[1] and "(int) scaled = 2" in fv[1], out
    # 3: a method: self (a class instance) and the argument, read through Swift's type metadata in the process
    assert re.search(rf"DebugProbe`Counter\.bump\(step=20\) at main\.swift:{bump}", r["continue"][1]), out
    assert re.search(r'\(DebugProbe\.Counter\) self = 0x[0-9a-f]+ \(count = 0, name = "clicks"\)', fv[2]), out
    assert '(String) self.name = "clicks"' in r["v self.name"][0] and "(Int) step = 20" in r["v step"][0], out
    assert "result 20 0 20" in out and "exited with status = 0" in r["continue"][2], out


def test_expressions(program, device_data):
    """expr / po: LLDB's Swift compiler with isim's SDK (target.sdk-path) and resource directory (isim debug's LLDB
    layout), the program's module from its N_AST entry; code it compiles runs in the app's process"""
    bump, helper = line_of("main.swift", "bump"), line_of("helper.c", "helper")
    out = debug(program, device_data, f"breakpoint set -f helper.c -l {helper} -N helper",
                f"breakpoint set -f main.swift -l {bump}", "run",
                "expr scaled * 3",                                        # C, in helper_scale
                "breakpoint disable helper", "continue",
                "expr step + 1", "expr self.name.count", "expr self.name + \"!\"", "po self",
                "expr Point(x: step, y: 2)", "expr self.bump(by: 1)", "v self.count", "continue")
    assert "(int) $0 = 6" in out, out
    assert "(Int) $R0 = 21" in out, out
    assert "(Int) $R1 = 6" in out, out
    assert '(String) $R2 = "clicks!"' in out, out
    assert re.search(r"<Counter: 0x[0-9a-f]+>", out), out
    assert "(DebugProbe.Point) $R3 = (x = 20, y = 2)" in out, out
    assert "(Int) $R4 = 0" in out and "(Int) self.count = 1" in out, out       # bump(by:) ran in the app
    assert "result 20 0 21" in out and "exited with status = 0" in out, out    # count: 1 + 20


def test_isim_build_app(tmp_path, device_data):
    """an app from Xcode's iOS App template built by `isim build` (Debug): the debug map and the module's path are in
    the executable; a breakpoint in its SwiftUI view's body stops there, and expressions evaluate in that frame (LLDB
    imports the app's module and SwiftUI's from isim's SDK)"""
    proj = tmp_path / "proj"
    proj.mkdir()
    p = run(ISIM, "new", "Probe", "-o", proj, cwd=proj)
    assert p.returncode == 0, p.stdout
    p = run(ISIM, "build", "-project", proj / "Probe.xcodeproj", "-scheme", "Probe", "-o", proj / "build", cwd=proj,
            timeout=900)
    assert p.returncode == 0 and "done:" in p.stdout, p.stdout[-3000:]
    app = Path(p.stdout.rsplit("done:", 1)[1].strip().splitlines()[0])
    dsymutil = shutil.which("dsymutil") or shutil.which("llvm-dsymutil")
    if dsymutil:                                                # the stabs: N_AST (the module), N_OSO (the .o)
        stabs = run(dsymutil, "-s", app / "Probe").stdout
        assert re.search(r"N_AST .*Probe\.swiftmodule'", stabs) and re.search(r"N_OSO .*Probe\.o'", stabs), stabs
    src = (proj / "Probe" / "ContentView.swift").read_text().splitlines()
    line = next(i for i, s in enumerate(src, 1) if 'Text("Hello, world!")' in s)
    out = debug(app, device_data, f"breakpoint set -f ContentView.swift -l {line}", "run", "bt 1", "expr 40 + 2",
                "expr String(describing: ContentView.self)", "process kill")
    s = stops(out)
    assert s and re.search(rf"Probe`closure #1\(\) in ContentView\.body\.getter at ContentView\.swift:{line}", s[0]), out
    assert "(Int) $R0 = 42" in out and '(String) $R1 = "ContentView"' in out, out


def test_attach_wait_for_debugger(program, device_data):
    """isim run --wait-for-debugger: the app waits before its code runs; isim debug --attach PID stops it in bump"""
    bump = line_of("main.swift", "bump")
    app = subprocess.Popen([str(ISIM), "run", str(program), "--headless", "--wait-for-debugger"],
                           env=dict(os.environ, ISIM_DATA=str(device_data)), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, errors="replace")
    lines, waiting = [], threading.Event()

    def read():
        for line in app.stdout:
            lines.append(line)
            if "waiting for a debugger" in line:
                waiting.set()
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        assert waiting.wait(60), "".join(lines)
        m = re.search(r"DebugProbe is waiting for a debugger: pid (\d+)", "".join(lines))
        assert m, "".join(lines)
        out = debug(program, device_data, f"breakpoint set -f main.swift -l {bump}", "continue", "bt", "v self",
                    "detach", attach=int(m.group(1)))
        s = [t for t in stops(out) if t.startswith("stop reason = breakpoint")]    # (the attach stops it: SIGSTOP)
        assert s and re.search(rf"DebugProbe`Counter\.bump\(step=20\) at main\.swift:{bump}", s[0]), out
        assert re.search(r"frame #1: 0x[0-9a-f]+ DebugProbe`main at main\.swift:\d+", out), out    # bt
        assert re.search(r'\(DebugProbe\.Counter\) self = 0x[0-9a-f]+ \(count = 0, name = "clicks"\)', out), out
        assert app.wait(120) == 0, "".join(lines)               # detached: the app goes on and ends normally
        reader.join(10)
        assert "result 20 0 20" in "".join(lines), "".join(lines)
    finally:
        if app.poll() is None:
            app.kill()
