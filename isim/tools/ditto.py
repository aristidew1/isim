#!/usr/bin/env python3
"""isim ditto: macOS's ditto(1) for the shell script build phases `isim build` runs (self-authored, from Apple's
documented behaviour: `man ditto`). Build scripts call it to copy files and folders (XcodeGen's "Copy Swift
Objective-C Interface Header" phase: `ditto "${SCRIPT_INPUT_FILE_0}" "${SCRIPT_OUTPUT_FILE_0}"`) and to make or
unpack zip archives (`ditto -c -k --keepParent App.app App.zip`).

  ditto [options] src_file dst_file
  ditto [options] src ... dst_directory
  ditto -c -k [--keepParent] [--sequesterRsrc] [--zlibCompressionLevel N] src dst_archive.zip
  ditto -x -k src_archive.zip ... dst_directory

Copying, as ditto does:
  * a source folder's contents are merged into the destination folder (created when missing, with its parents);
    existing files are replaced;
  * a source file is copied to dst_file, or into dst_directory when that is a folder or there are several sources;
    the destination's missing parent folders are created;
  * symbolic links are copied as links; hard links between copied files stay hard links; permissions, modification
    and access times are kept, and the owner and group when run as root;
  * extended attributes are copied (--noextattr: not), POSIX ACLs too (their extended attributes; --noacl: not).
Options with nothing to act on in a Linux file system are accepted with ditto's meaning, which then changes nothing:
--rsrc / --norsrc (Linux files have no resource forks), --qtn (no quarantine attribute is set on Linux; --noqtn
leaves out one copied from a Mac), --preserveHFSCompression / --nopreserveHFSCompression (no HFS+ compression),
--nocache and --clone / --noclone (how the bytes are copied, not what is copied: copies use copy_file_range, which
clones where the file system can).
Not available, and refused with a message instead of being ignored: CPIO archives (-c / -x without -k, -z, -j),
--arch (thinning universal binaries), --bom, --hfsCompression, --persistRootless, --password, and --sequesterRsrc
for files that do have extended attributes (their AppleDouble form is not written).
Output: -v prints a line for each source, -V a line for each file, link and folder copied (on stderr).
"""
import os
import stat
import sys
import time
import zipfile

USAGE = """usage: ditto [ <options> ] src [ ... src ] dst
    <options> are any of:
    -h                         print full usage
    -v                         print a line of status for each source copied
    -V                         print a line of status for every file copied
    -X                         no descending into directories with a different device ID
    -c                         create an archive at dst (only PKZip, with -k)
    -x                         src(s) are archives (only PKZip, with -k)
    -k                         archives are PKZip
    --keepParent               parent directory name src is embedded in dst_archive
    --sequesterRsrc            resources and metadata kept under __MACOSX (none on Linux files)
    --zlibCompressionLevel num use compression level 'num' when creating a PKZip archive
    --[no]rsrc --[no]extattr --[no]acl --[no]qtn --[no]clone --nocache --[no]preserveHFSCompression
"""

# ditto's options that need something Linux has not: refused with the reason, never silently ignored
REFUSED = {
    '-z': 'CPIO archives (gzip) are not supported by isim\'s ditto; use -k (PKZip)',
    '-j': 'CPIO archives (bzip2) are not supported by isim\'s ditto; use -k (PKZip)',
    '--arch': 'thinning universal binaries (--arch) is not supported by isim\'s ditto',
    '--bom': 'copying by bill of materials (--bom) is not supported by isim\'s ditto',
    '--hfsCompression': 'HFS+ compression (--hfsCompression) does not exist on Linux file systems',
    '--persistRootless': 'System Integrity Protection flags (--persistRootless) do not exist on Linux',
    '--password': 'encrypted PKZip archives (--password) are not supported by isim\'s ditto',
}
FLAGS = {'-v', '-V', '-X', '-c', '-x', '-k', '--keepParent', '--sequesterRsrc', '--rsrc', '--norsrc', '--extattr',
         '--noextattr', '--acl', '--noacl', '--qtn', '--noqtn', '--nocache', '--clone', '--noclone',
         '--preserveHFSCompression', '--nopreserveHFSCompression'}
ACL_XATTRS = ('system.posix_acl_access', 'system.posix_acl_default')


class DittoError(Exception):
    pass


def fail(msg):
    print(f'ditto: {msg}', file=sys.stderr)
    sys.exit(1)


class Options:
    def __init__(self):
        self.verbose = self.very_verbose = self.one_device = False
        self.create = self.extract = self.pkzip = self.keep_parent = self.sequester = False
        self.extattr = self.acl = self.qtn = True
        self.level = None


def parse(argv):
    o = Options()
    operands = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--':
            operands += argv[i + 1:]
            break
        if a in ('-h', '--help'):
            sys.stdout.write(USAGE)
            sys.exit(0)
        if not a.startswith('-') or a == '-' or operands:
            operands.append(a)
            i += 1
            continue
        if a in REFUSED:
            fail(REFUSED[a])
        if a == '--zlibCompressionLevel':
            if i + 1 >= len(argv) or not argv[i + 1].isdigit() or not 0 <= int(argv[i + 1]) <= 9:
                fail('--zlibCompressionLevel needs a level from 0 to 9')
            o.level = int(argv[i + 1])
            i += 2
            continue
        if a.startswith('--'):
            if a not in FLAGS:
                fail(f'unrecognized option {a!r} (isim\'s ditto implements ditto\'s copy and PKZip modes; see -h)')
            flags = [a]
        else:                                  # grouped single-letter flags: -ck, -xk, -cvk ...
            flags = ['-' + c for c in a[1:]]
            for f in flags:
                if f in REFUSED:
                    fail(REFUSED[f])
                if f not in FLAGS:
                    fail(f'unrecognized option {f!r} (see -h)')
        for f in flags:
            if f == '-v': o.verbose = True
            elif f == '-V': o.verbose = o.very_verbose = True
            elif f == '-X': o.one_device = True
            elif f == '-c': o.create = True
            elif f == '-x': o.extract = True
            elif f == '-k': o.pkzip = True
            elif f == '--keepParent': o.keep_parent = True
            elif f == '--sequesterRsrc': o.sequester = True
            elif f in ('--extattr', '--noextattr'): o.extattr = f == '--extattr'
            elif f in ('--acl', '--noacl'): o.acl = f == '--acl'
            elif f in ('--qtn', '--noqtn'): o.qtn = f == '--qtn'
            # --rsrc/--norsrc, --nocache, --clone/--noclone, --[no]preserveHFSCompression: nothing to act on (above)
        i += 1
    if o.create and o.extract:
        fail('-c and -x cannot be used together')
    if (o.create or o.extract) and not o.pkzip:
        fail('CPIO archives are not supported by isim\'s ditto; use -k (PKZip)')
    if o.pkzip and not (o.create or o.extract):
        fail('-k needs -c (create an archive) or -x (extract archives)')
    if len(operands) < 2:
        sys.stderr.write(USAGE)
        sys.exit(1)
    return o, operands


# ---------------- copying ----------------
def xattr_names(path):
    try:
        return os.listxattr(path, follow_symlinks=False)
    except OSError:
        return []


def copy_xattrs(o, src, dst):
    if not o.extattr and not o.acl:
        return
    for name in xattr_names(src):
        is_acl = name in ACL_XATTRS
        if (is_acl and not o.acl) or (not is_acl and not o.extattr):
            continue
        if not o.qtn and name.endswith('com.apple.quarantine'):
            continue
        try:
            os.setxattr(dst, name, os.getxattr(src, name, follow_symlinks=False), follow_symlinks=False)
        except OSError:
            pass                               # (a destination file system without that attribute namespace)


def copy_meta(o, src, dst, st):
    if os.geteuid() == 0:
        try:
            os.lchown(dst, st.st_uid, st.st_gid)
        except OSError:
            pass
    if not stat.S_ISLNK(st.st_mode):
        os.chmod(dst, stat.S_IMODE(st.st_mode))
        copy_xattrs(o, src, dst)
    os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns), follow_symlinks=False)


def remove_existing(dst, keep_dir=False):
    try:
        st = os.lstat(dst)
    except FileNotFoundError:
        return
    if stat.S_ISDIR(st.st_mode):
        if keep_dir:
            return
        for root, dirs, files in os.walk(dst, topdown=False):
            for f in files:
                os.unlink(os.path.join(root, f))
            for d in dirs:
                p = os.path.join(root, d)
                os.unlink(p) if os.path.islink(p) else os.rmdir(p)
        os.rmdir(dst)
    else:
        os.unlink(dst)


class Copier:
    def __init__(self, o):
        self.o = o
        self.links = {}                        # (dev, ino) of a multiply-linked source -> its first copy

    def file(self, src, dst, st, label):
        remove_existing(dst)
        key = (st.st_dev, st.st_ino)
        if st.st_nlink > 1 and key in self.links:
            os.link(self.links[key], dst)
            if self.o.very_verbose:
                print(f'linking {label} -> {self.links[key]}', file=sys.stderr)
            return
        if stat.S_ISLNK(st.st_mode):
            os.symlink(os.readlink(src), dst)
            what = 'symlink'
        elif stat.S_ISREG(st.st_mode):
            with open(src, 'rb') as fi, open(dst, 'wb') as fo:
                size = os.fstat(fi.fileno()).st_size
                done = 0
                while done < size:
                    try:
                        n = os.copy_file_range(fi.fileno(), fo.fileno(), size - done)
                    except (AttributeError, OSError):
                        n = 0
                    if n <= 0:
                        fi.seek(done)
                        fo.seek(done)
                        while chunk := fi.read(1 << 20):
                            fo.write(chunk)
                        break
                    done += n
            what = 'file'
        elif stat.S_ISFIFO(st.st_mode):
            os.mkfifo(dst, stat.S_IMODE(st.st_mode))
            what = 'fifo'
        elif stat.S_ISCHR(st.st_mode) or stat.S_ISBLK(st.st_mode):
            os.mknod(dst, st.st_mode, st.st_rdev)
            what = 'device'
        else:
            raise DittoError(f'{src}: unsupported file type')
        copy_meta(self.o, src, dst, st)
        if st.st_nlink > 1:
            self.links[key] = dst
        if self.o.very_verbose:
            print(f'copying {what} {label} ... ' + (f'{st.st_size} bytes for {label}' if what == 'file' else label),
                  file=sys.stderr)

    def tree(self, src, dst, dev, rel='.'):
        """the contents of folder src merged into folder dst"""
        st = os.lstat(src)
        try:
            dst_st = os.stat(dst)
            if not stat.S_ISDIR(dst_st.st_mode):
                remove_existing(dst)
                raise FileNotFoundError
        except FileNotFoundError:
            os.makedirs(dst, exist_ok=True)
        for name in sorted(os.listdir(src)):
            s, d, r = os.path.join(src, name), os.path.join(dst, name), os.path.join(rel, name)
            cst = os.lstat(s)
            if stat.S_ISDIR(cst.st_mode):
                if self.o.one_device and cst.st_dev != dev:
                    continue                   # -X: not into another file system
                if os.path.lexists(d) and not os.path.isdir(d):
                    remove_existing(d)
                if self.o.very_verbose:
                    print(f'copying directory {r}', file=sys.stderr)
                self.tree(s, d, dev, r)
            else:
                self.file(s, d, cst, r)
        copy_meta(self.o, src, dst, st)


def copy_main(o, operands):
    *srcs, dst = operands
    c = Copier(o)
    status = 0
    dst_is_dir = os.path.isdir(dst)
    for src in srcs:
        try:
            st = os.lstat(src)
        except OSError as e:
            print(f'ditto: {src}: {e.strerror}', file=sys.stderr)
            status = 1
            continue
        if o.verbose:
            print(f'>>> Copying {src}', file=sys.stderr)
        try:
            if stat.S_ISDIR(st.st_mode):
                if os.path.lexists(dst) and not os.path.isdir(dst):
                    raise DittoError(f'{dst}: Not a directory')
                c.tree(src, dst, st.st_dev)
            else:
                target = os.path.join(dst, os.path.basename(src.rstrip('/'))) if dst_is_dir or len(srcs) > 1 else dst
                parent = os.path.dirname(os.path.abspath(target))
                os.makedirs(parent, exist_ok=True)
                if os.path.lexists(target) and os.path.samefile(src, target) and not stat.S_ISLNK(st.st_mode):
                    continue                   # (a file onto itself)
                c.file(src, target, st, os.path.basename(src))
            dst_is_dir = dst_is_dir or os.path.isdir(dst)
        except (OSError, DittoError) as e:
            print(f'ditto: {e}', file=sys.stderr)
            status = 1
    return status


# ---------------- PKZip archives ----------------
def zip_entries(src, keep_parent):
    """(path in the archive, file system path) for src (a file, or a folder: its contents, or the folder itself)"""
    src = src.rstrip('/') or '/'
    base = os.path.basename(src)
    if not os.path.isdir(src) or os.path.islink(src):
        yield base, src
        return
    if keep_parent:
        yield base + '/', src
    prefix = base + '/' if keep_parent else ''
    for root, dirs, files in os.walk(src):
        dirs.sort()
        rel = os.path.relpath(root, src)
        rel = '' if rel == '.' else rel + '/'
        for d in list(dirs):
            p = os.path.join(root, d)
            if os.path.islink(p):              # a link to a folder: stored as a link, not followed
                dirs.remove(d)
                files.append(d)
            else:
                yield prefix + rel + d + '/', p
        for f in sorted(files):
            yield prefix + rel + f, os.path.join(root, f)


def create_zip(o, operands):
    if len(operands) != 2:
        fail('-c takes one source and the archive to write')
    src, dst = operands
    if not os.path.lexists(src):
        fail(f'{src}: No such file or directory')
    entries = list(zip_entries(src, o.keep_parent))
    if o.sequester:
        with_meta = [p for _, p in entries if xattr_names(p)]
        if with_meta:
            fail(f'--sequesterRsrc: {with_meta[0]} has extended attributes, whose __MACOSX AppleDouble form isim\'s '
                 f'ditto does not write (files without them need no __MACOSX entry)')
    level = 6 if o.level is None else o.level
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    tmp = dst + '.ditto-partial'
    with zipfile.ZipFile(tmp, 'w') as z:
        for name, path in entries:
            st = os.lstat(path)
            info = zipfile.ZipInfo(name, date_time=max((1980, 1, 1, 0, 0, 0), tuple(time.localtime(st.st_mtime)[:6])))
            info.create_system = 3             # Unix: the mode is in external_attr
            info.external_attr = (st.st_mode & 0xFFFF) << 16
            if stat.S_ISDIR(st.st_mode):
                info.external_attr |= 0x10     # MS-DOS directory flag
                z.writestr(info, b'')
            elif stat.S_ISLNK(st.st_mode):
                z.writestr(info, os.readlink(path).encode())
            elif stat.S_ISREG(st.st_mode):
                info.compress_type = zipfile.ZIP_DEFLATED if level else zipfile.ZIP_STORED
                with open(path, 'rb') as f:
                    z.writestr(info, f.read(), compress_type=info.compress_type, compresslevel=level or None)
            else:
                os.unlink(tmp)
                fail(f'{path}: cannot store this file type in a PKZip archive')
            if o.very_verbose:
                print(f'adding {name}', file=sys.stderr)
    os.replace(tmp, dst)
    if o.verbose:
        print(f'>>> Copying {src}', file=sys.stderr)
    return 0


def extract_zip(o, operands):
    *archives, dst = operands
    os.makedirs(dst, exist_ok=True)
    root = os.path.realpath(dst)
    for a in archives:
        if o.verbose:
            print(f'>>> Copying {a}', file=sys.stderr)
        try:
            z = zipfile.ZipFile(a)
        except (OSError, zipfile.BadZipFile) as e:
            fail(f'{a}: not a PKZip archive ({e})')
        skipped = 0
        dirs = []
        with z:
            for info in z.infolist():
                name = info.filename
                if name.startswith('__MACOSX/') or '/__MACOSX/' in name:
                    skipped += 1               # AppleDouble resources / Finder metadata: nothing holds them on Linux
                    continue
                target = os.path.realpath(os.path.join(dst, name))
                if target != root and not target.startswith(root + os.sep):
                    fail(f'{a}: {name}: entry outside the destination folder')
                mode = info.external_attr >> 16 if info.create_system == 3 else 0
                if name.endswith('/') or stat.S_ISDIR(mode):
                    os.makedirs(target, exist_ok=True)
                    dirs.append((target, mode, info))
                    continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                remove_existing(target)
                if stat.S_ISLNK(mode):
                    os.symlink(z.read(info).decode(), target)
                else:
                    with z.open(info) as fi, open(target, 'wb') as fo:
                        while chunk := fi.read(1 << 20):
                            fo.write(chunk)
                    if stat.S_IMODE(mode):
                        os.chmod(target, stat.S_IMODE(mode))
                t = time.mktime(info.date_time + (0, 0, -1))
                os.utime(target, (t, t), follow_symlinks=False)
                if o.very_verbose:
                    print(f'extracting {name}', file=sys.stderr)
            for target, mode, info in reversed(dirs):
                if stat.S_IMODE(mode):
                    os.chmod(target, stat.S_IMODE(mode))
                t = time.mktime(info.date_time + (0, 0, -1))
                os.utime(target, (t, t))
        if skipped:
            print(f'ditto: {a}: {skipped} __MACOSX entries (resource forks and Finder metadata) not applied: Linux files '
                  f'have neither', file=sys.stderr)
    return 0


def main(argv):
    o, operands = parse(argv)
    if o.create:
        return create_zip(o, operands)
    if o.extract:
        return extract_zip(o, operands)
    return copy_main(o, operands)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
