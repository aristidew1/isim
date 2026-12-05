"""isim's LLDB support: source-level debugging of the iOS apps isim runs (docs/DEBUGGING.md).

On isim an app runs inside a Linux process, isim-runtime, whose own Mach-O loader maps the app and its dylibs. LLDB's
Linux dynamic-loader plug-in lists only the process's ELF libraries, so on its own LLDB knows nothing of the app. The
loader lists the Mach-O images it links the way dyld lists them for debuggers on iOS: `isim_dyld_all_image_infos`
(the layout of dyld's dyld_all_image_infos, version 1) and a notification function it calls when images are added or
removed (isim/runtime/loader.c, "the debugger interface"). This module breaks on that function and adds each image to
the target from its file, loaded at its slide, as LLDB's Darwin dynamic loader does on a Mac. LLDB then has the app's
symbols, its DWARF (the debug map's .o files, or the dSYM where Xcode puts it) and its unwind information: breakpoints
on source lines, stepping, backtraces through the app's frames and `frame variable` work.

Load it once the target exists (after `target create` or an attach); `isim debug` does this for you:

    (lldb) command script import <isim>/bin/isim_lldb.py

Commands: `isim-images` lists the images it loaded and their slides; `isim-sync` installs the support on the selected
target and re-reads the loader's list (after importing the module before the target existed), or, with no process,
drops the images of the one that ended.
"""
import os
import struct
import threading

import lldb

INFOS = "isim_dyld_all_image_infos"          # struct { uint32 version, infoArrayCount; info *infoArray; notifier; ... }
NOTIFIER = "isim_dyld_image_notifier"         # void (int mode, uint32 count, const info *)
BREAKPOINT_NAME = "isim_images"           # (breakpoint names allow no - or .)
TRIPLE = "x86_64-apple-ios-simulator"         # the only images isim's loader maps (thin x86_64, LC_BUILD_VERSION 7)
LC_SEGMENT_64, LC_UUID = 0x19, 0x1B
MH_MAGIC_64 = 0xFEEDFACF


def _log(msg):
    print(f"isim: {msg}")


# ---------------------------------------------------------------- the loader's image list

def _infos_address(target):
    """the load address of isim_dyld_all_image_infos in isim-runtime, or None (not an isim process, not loaded yet)"""
    for ctx in target.FindSymbols(INFOS, lldb.eSymbolTypeData):
        addr = ctx.GetSymbol().GetStartAddress().GetLoadAddress(target)
        if addr != lldb.LLDB_INVALID_ADDRESS:
            return addr
    return None


def _read(process, addr, size):
    err = lldb.SBError()
    data = process.ReadMemory(addr, size, err) if size else b""
    if not err.Success() or data is None or len(data) != size:
        raise RuntimeError(f"cannot read {size} bytes at {addr:#x}: {err.GetCString()}")
    return data


def read_images(target, process):
    """[(mach header address, path)] the loader lists, or None when this is not an isim-runtime process"""
    addr = _infos_address(target)
    if addr is None:
        return None
    version, count, array = struct.unpack("<IIQ", _read(process, addr, 16))
    if version < 1 or not array:
        return []
    images = []
    raw = _read(process, array, 24 * count)
    err = lldb.SBError()
    for i in range(count):
        header, path_addr, _mtime = struct.unpack_from("<QQQ", raw, 24 * i)
        path = process.ReadCStringFromMemory(path_addr, 4096, err)
        if header and path:
            images.append((header, path))
    return images


def _image_identity(process, header):
    """(UUID string, __TEXT vmaddr) from the mapped image's load commands"""
    magic, _cpu, _sub, _ftype, ncmds, sizeofcmds = struct.unpack("<IiiIII", _read(process, header, 24))
    if magic != MH_MAGIC_64:
        raise RuntimeError(f"no Mach-O header at {header:#x}")
    cmds = _read(process, header + 32, sizeofcmds)
    uuid, text = None, None
    off = 0
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", cmds, off)
        if cmd == LC_UUID:
            u = cmds[off + 8:off + 24].hex().upper()
            uuid = f"{u[:8]}-{u[8:12]}-{u[12:16]}-{u[16:20]}-{u[20:]}"
        elif cmd == LC_SEGMENT_64 and cmds[off + 8:off + 24].rstrip(b"\0") == b"__TEXT":
            text = struct.unpack_from("<Q", cmds, off + 24)[0]
        off += size
    if text is None:
        raise RuntimeError(f"image at {header:#x} has no __TEXT segment")
    return uuid, text


def _is_guest(module):
    return module.GetTriple().startswith("x86_64-apple-")


def _header_of(target, module):
    return module.GetObjectFileHeaderAddress().GetLoadAddress(target)


BUNDLES = (".app", ".appex", ".framework", ".bundle", ".xctest")


def _dsym_of(path):
    """the DWARF file of the image's dSYM where Xcode puts it: App.app.dSYM next to App.app (Foo.framework.dSYM, ...),
    or a bare executable's Tool.dSYM next to it; None (LLDB then reads the debug map's .o files). On a Mac LLDB finds
    dSYMs itself (DebugSymbols, Spotlight); Swift's LLDB for Linux is built without that plug-in."""
    name = os.path.basename(path)
    bundle = os.path.dirname(path)
    for dsym in ([bundle + ".dSYM"] if bundle.endswith(BUNDLES) else []) + [path + ".dSYM"]:
        dwarf = os.path.join(dsym, "Contents", "Resources", "DWARF", name)
        if os.path.isfile(dwarf):
            return dwarf
    return None


def sync(target, process, quiet=True):
    """makes the target's Mach-O modules the images the loader lists: adds new ones at their slides, removes gone ones"""
    images = read_images(target, process)
    if images is None:
        return 0
    want = {h: p for h, p in images}
    have = {}
    for m in list(target.module_iter()):
        if not _is_guest(m):
            continue
        h = _header_of(target, m)
        if h in want and h not in have:
            have[h] = m
        else:                                               # an image of an earlier run, or one the loader removed
            target.ClearModuleLoadAddress(m)
            target.RemoveModule(m)
    added = 0
    for header, path in images:
        if header in have:
            continue
        try:
            uuid, text = _image_identity(process, header)
        except RuntimeError as e:
            _log(f"{path}: {e}")
            continue
        module = target.AddModule(path, TRIPLE, uuid, _dsym_of(path))
        if not module.IsValid():
            _log(f"{path}: cannot load it (the file changed since the app started? UUID {uuid})")
            continue
        err = target.SetModuleLoadAddress(module, header - text)
        if not err.Success():
            _log(f"{path}: cannot set its load address: {err.GetCString()}")
            continue
        added += 1
        if not quiet:
            _log(f"loaded {path} at {header:#x}")
    return added


def remove_all(target):
    for m in list(target.module_iter()):
        if _is_guest(m):
            target.ClearModuleLoadAddress(m)
            target.RemoveModule(m)


# ---------------------------------------------------------------- the notification breakpoint

def notification_hit(frame, bp_loc, extra_args, internal_dict):
    """the loader added or removed images (dyld_image_adding / dyld_image_removing): re-read its list; never stops"""
    try:
        process = frame.GetThread().GetProcess()
        _watch_exit(process)
        sync(process.GetTarget(), process)
    except Exception as e:                                  # a debugging session must go on
        _log(f"reading the image list failed: {e}")
    return False


def install(target):
    """breaks on the loader's notification in `target` (once); reads the current list if the process runs"""
    if not _breakpoints_named(target):
        name = lldb.SBBreakpointName(target, BREAKPOINT_NAME)
        name.SetAllowList(False)                            # isim's own: not in `breakpoint list`, not deleted by
        name.SetAllowDelete(False)                          # `breakpoint delete` / disabled by `breakpoint disable`
        name.SetAllowDisable(False)
        bp = target.BreakpointCreateByName(NOTIFIER)
        bp.SetScriptCallbackFunction(f"{__name__}.notification_hit")
        bp.AddName(BREAKPOINT_NAME)
    process = target.GetProcess()
    if _alive(process):
        _watch_exit(process)
        if _infos_address(target) is None and target.FindModule(lldb.SBFileSpec("isim-runtime")).IsValid():
            _log("this isim-runtime lists no images for debuggers (an isim from before that support): no app symbols")
        sync(target, process)
    else:                                                   # images of a process that is gone
        remove_all(target)


def _alive(process):
    return process.IsValid() and process.GetState() not in (lldb.eStateExited, lldb.eStateDetached,
                                                             lldb.eStateInvalid, lldb.eStateUnloaded)


def _breakpoints_named(target):
    bps = lldb.SBBreakpointList(target)
    target.FindBreakpointsByName(BREAKPOINT_NAME, bps)
    return [bps.GetBreakpointAtIndex(i) for i in range(bps.GetSize())]


# ---------------------------------------------------------------- process exits

# When a process ends (exit, kill, crash, detach), its Mach-O modules go: the app's executable is a Mach-O MH_EXECUTE,
# which LLDB makes the target's executable (isim-runtime, a PIE, counts as a shared library for it), and `run` must
# start isim-runtime again. The loader reports its images removed at a normal exit; a listener on each process's
# state changes covers the other ends. (A listener for every process by event class gets nothing: LLDB's debugger
# holds those bits.)
_listener = None
_watched = set()


def _watch_exit(process):
    global _listener
    if _listener is None:
        _listener = lldb.SBListener("isim_lldb")
        threading.Thread(target=_exits, args=(_listener,), name="isim_lldb exits", daemon=True).start()
    if process.GetUniqueID() not in _watched:
        _watched.add(process.GetUniqueID())
        _listener.StartListeningForEvents(process.GetBroadcaster(), lldb.SBProcess.eBroadcastBitStateChanged)


def _exits(listener):
    event = lldb.SBEvent()
    while True:
        if not listener.WaitForEvent(3600, event) or not lldb.SBProcess.EventIsProcessEvent(event):
            continue
        if lldb.SBProcess.GetStateFromEvent(event) in (lldb.eStateExited, lldb.eStateDetached):
            try:
                process = lldb.SBProcess.GetProcessFromEvent(event)
                _watched.discard(process.GetUniqueID())
                remove_all(process.GetTarget())
            except Exception:
                pass


# ---------------------------------------------------------------- commands

def cmd_sync(debugger, command, result, internal_dict):
    """isim-sync: install isim's support on the selected target and re-read the loader's image list"""
    target = debugger.GetSelectedTarget()
    if not target.IsValid():
        result.SetError("no target")
        return
    install(target)
    process = target.GetProcess()
    if not _alive(process):
        result.AppendMessage("isim: no process; the images load when it starts")
        return
    images = read_images(target, process)
    if images is None:
        result.AppendMessage("isim: no image list in this process (not isim-runtime, or before its loader ran)")
    else:
        result.AppendMessage(f"isim: {len(images)} images")


def cmd_images(debugger, command, result, internal_dict):
    """isim-images: the app's Mach-O images loaded into the target, with their slides"""
    target = debugger.GetSelectedTarget()
    for m in target.module_iter():
        if _is_guest(m):
            header = _header_of(target, m)
            text = m.FindSection("__TEXT")
            slide = header - text.GetFileAddress() if text.IsValid() and header != lldb.LLDB_INVALID_ADDRESS else 0
            result.AppendMessage(f"{header:#018x} slide {slide:#x} {m.GetFileSpec().fullpath}")


def __lldb_init_module(debugger, internal_dict):
    debugger.HandleCommand(f"command script add -o -f {__name__}.cmd_sync isim-sync")
    debugger.HandleCommand(f"command script add -o -f {__name__}.cmd_images isim-images")
    for i in range(debugger.GetNumTargets()):
        install(debugger.GetTargetAtIndex(i))
