# Debugging apps with LLDB

`isim debug` runs an app under LLDB with isim's support: breakpoints on the app's Swift, Objective-C and C source
lines, stepping, backtraces through the app's frames, `frame variable` / `v`, and Swift expressions (`expr`, `po`).
It is Xcode's debugger, from the command line.

```bash
isim build -project MyApp.xcodeproj -scheme MyApp      # Debug (the default): -Onone, -g
isim debug build/Debug-iphonesimulator/MyApp.app       # LLDB, with the app as its target
(lldb) b ContentView.swift:42
(lldb) run
```

## Building with debug information

LLDB needs the app's DWARF. As with Xcode's Debug configuration, it stays in the object files: the linker writes a
*debug map* (N_OSO entries naming each `.o`) into the executable, and LLDB reads the DWARF from those `.o` files, which
must still be where they were built.

- `isim build` in the Debug configuration (its default) compiles Swift and C/Objective-C with `-g`, packages
  included, Swift with `-Onone`, and links the app's Swift module path into it (`-add_ast_path`, as Xcode's Debug
  builds do: LLDB imports that module to evaluate Swift expressions in the app's frames).
- By hand: `isim swiftc -g -Onone -emit-module -emit-module-path M.swiftmodule ...` and `isim cc -g -O0 ...`, linked
  with `isim cc ... -Wl,-add_ast_path,M.swiftmodule` (LLVM's `ld64.lld` writes the debug map).
- A dSYM works too (`dsymutil App`): isim's support loads `App.app.dSYM` next to `App.app` (or `Tool.dSYM` next to
  a bare executable) where Xcode puts them; elsewhere, `(lldb) target symbols add Path/App.dSYM`.

## Running an app under the debugger

```bash
isim debug [lldb options] [run options] <App.app|executable> [app arguments...]
```

The app runs alone, without the home screen (as `ISIM_STANDALONE=1 isim run`), in its own window or, with
`--headless`, without one; the run options are `isim run`'s (`--device`, `--os`, `--dark`, `--headless`, `--script`,
`--control`). LLDB starts with the app loaded and not yet running: set breakpoints, then `run`. They resolve when the
app's images are mapped, before any of their code runs, so breakpoints in initializers and `main` work too. After the
app ends, `run` starts it again with the same breakpoints.

The lldb options pass through to LLDB: `-o CMD` / `-s FILE` run commands once the app is loaded, `-O CMD` / `-S FILE`
before, and `-b` quits at the end (batch mode, for scripts and AI agents):

```bash
isim debug -b -o "b main.swift:13" -o run -o bt -o "frame variable" -o continue --headless MyTool
```

## Attaching to a running app

```bash
isim run MyApp.app --wait-for-debugger      # prints: isim: MyApp is waiting for a debugger: pid 4242 (...)
isim debug --attach 4242                    # in another terminal
(lldb) b ContentView.swift:42
(lldb) continue
```

`--wait-for-debugger` (Xcode's "Wait for the executable to be launched") makes the app's process wait, once its
images are mapped and before any of their code runs, until a debugger attaches. It sets `ISIM_WAIT_FOR_DEBUGGER` to
the app's executable name, which only the app's process matches (with the device window, the home screen's process
does not wait); `ISIM_WAIT_FOR_DEBUGGER=1` makes every app process wait. A waiting app lets any debugger of the same
user attach to it (Linux's Yama `ptrace_scope` 1, Ubuntu's default, otherwise only lets a process trace its own
children). `--attach` works with any isim app process (`pgrep -a isim-runtime`), waiting or not; `detach` lets it go on.

## What works, and what does not

Measured with Swift 6.2.4's LLDB on Linux (x86_64); `isim/tests/debugger/test_debugger.py` checks the first rows:

| Feature | State |
|---|---|
| breakpoints on Swift / C / Objective-C source lines, on functions and methods, pending (set before `run`) | works |
| `bt`: the app's frames (function, arguments, file:line), down through isim's loader | works |
| `frame variable` / `v`: Swift structs, classes (`self`), arrays, strings; C and Objective-C locals, ivars, `_cmd` | works |
| `expr` / `po` with Swift: values, method calls run in the app (`expr self.bump(by: 1)`), new values (`expr Point(x: 1, y: 2)`) | works with `isim debug` (see below) |
| `expr` with C (`expr count * 2`) | works |
| stepping: `next`, `step`, `finish`, `up` / `down` | works (`step` into a call of a function without debug info, e.g. the standard library's, may stop once at the caller's `<compiler-generated>` line) |
| attaching (`isim debug --attach`, `--wait-for-debugger`), `detach` | works |
| crashes: LLDB stops at the faulting instruction (`signal SIGSEGV`), before isim's crash report | works |
| `run` again after the app exited, was killed or crashed | works (in a script, put `isim-sync` between `kill` and `run`) |
| the symbols of isim's frameworks and Swift runtime (`b swift_retain`) | works |
| Objective-C message sends in expressions (`p self.times` on an Objective-C object), `po` of an Objective-C object | does not work: LLDB looks for Apple's libobjc (`objc_msgSend`, its class tables), and isim's Objective-C runtime is its own, inside `isim-runtime` |
| isim's own code (`isim-runtime`, its libraries) | ordinary Linux frames, with isim's DWARF |

**Swift expressions.** `expr` and `po` compile Swift in LLDB's embedded compiler, which needs what `isim swiftc` uses:
the SDK (`isim debug` sets `target.sdk-path`) and isim's Swift resource directory (`<isim>/swift/resource`). LLDB takes
its resource directory from its own location, with no setting for it, so `isim debug` runs the toolchain's LLDB from a
layout of it in `~/.cache/isim/lldb/` whose `lib/swift` is isim's resource directory; `liblldb.so` is hard-linked there
(LLDB finds its own path through symbolic links), or copied once (214 MB for Swift 6.2.4) when it cannot be. The
app's module must be linked in with `-add_ast_path` (above). Each expression prints "Error while parsing SDK path from
debug info: ... not implemented for 'host' platform" first: Swift's LLDB for Linux cannot read the SDK from the debug
info, and uses `target.sdk-path` instead; the message is harmless. Without the layout (an `ISIM_LLDB`), the compiler
stops at "redefinition of module 'Dispatch'" (the Linux toolchain's resource directory) and `po` prints addresses.

**"Couldn't find the Objective-C runtime library in loaded images."** LLDB prints this once when it looks for Apple's
libobjc (the app's executable is a Mach-O, so it expects one); it is harmless.

## How it works

isim runs an app inside a Linux process, `isim-runtime`, whose own loader maps the app's Mach-O executable and dylibs
(isim's frameworks and Swift runtime included). LLDB debugs that process as a Linux one: its dynamic-loader plug-in
lists the ELF libraries, and nothing tells it about the Mach-O images.

The loader lists them the way dyld lists them for debuggers on iOS: `isim_dyld_all_image_infos` has the layout of
dyld's `dyld_all_image_infos`, version 1 (`version`, `infoArrayCount`, `infoArray` of `{imageLoadAddress,
imageFilePath, imageFileModDate}`, `notification`), and the loader calls the notification function,
`isim_dyld_image_notifier(mode, count, infos)`, with `dyld_image_adding` once new images are linked (at launch and on
`dlopen`, before their initializers run), and with `dyld_image_removing` when the process exits
(`isim/runtime/loader.c`, "the debugger interface"). It costs a table of pointers and an empty call per batch of
images, so it is always on.

isim's LLDB support, `isim_lldb.py` (installed next to `isim`), breaks on the notification function and adds each
listed image to the target from its file, checked against the mapped image's UUID and loaded at its slide (`target
modules add` + `target modules load --slide`), which is what LLDB's Darwin dynamic loader does with dyld's list on a
Mac. LLDB then treats the images as on a Mac: Mach-O symbols, the debug map and its DWARF, compact unwind and
`__eh_frame`, Swift reflection metadata read from the process. `isim debug` imports it; in another LLDB session:

```
(lldb) command script import <isim>/bin/isim_lldb.py     # after target create / attach
(lldb) isim-images                                        # the app's images and their slides
(lldb) isim-sync                                          # re-read the list (or install it on a new target)
```

The app's executable is a Mach-O `MH_EXECUTE`, so LLDB shows it as the target (`Target 0: (MyApp)`), as Xcode does.
When the process ends, the support removes the images again so that `run` starts `isim-runtime`: at a normal exit
from the loader's `dyld_image_removing` call, otherwise (kill, crash, detach) from the process's state change, which
it handles on a thread of its own; a script that runs `kill` and then at once `run` puts `isim-sync` in between.

Why not GDB's JIT interface (`__jit_debug_register_code`), which LLDB and GDB read on Linux: LLDB reads such objects
from memory as JIT modules, for which it reads no debug map (no DWARF, no source lines), and places a Mach-O's
sections with a heuristic made for MCJIT's relocated `.o` files, which puts a mapped executable's or dylib's segments
at wrong addresses (tried: `__PAGEZERO` over `__TEXT`, unsymbolicated frames).

## LLDB itself

`isim debug` runs `ISIM_LLDB` as it is if set; else the Swift 6.2.4 toolchain's `lldb` (`isim toolchain which`), from
the layout above; else `lldb` on `PATH`. Swift's LLDB links Python 3.12's shared library (`libpython3.12.so.1.0`) and
libxml2 2.x (`libxml2.so.2`). On a distribution without them (Kali, Debian testing, Fedora 41+, Arch), install
Python 3.12 beside the system's (for instance a python-build-standalone build) and tell `isim debug` where:

```bash
export ISIM_LLDB_LIBRARY_PATH=/opt/python3.12/lib:/opt/libxml2/lib   # directories LLDB's libraries are in
export ISIM_LLDB_PYTHONHOME=/opt/python3.12                          # that Python's home
```

The app does not inherit those settings: `isim debug` gives it the environment `isim run` would.
