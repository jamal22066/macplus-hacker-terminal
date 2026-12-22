#!/usr/bin/env python3
"""Build a small SCSI hard-disk image that a Macintosh Plus can mount, holding Microsoft BASIC and the Hacker program.

    python3 build.py --boot-image MY_BOOT_DISK.hda --basic msbasic --program hacker_dark.bas --out HD30_512.hda

A real Mac Plus ignores a bare HFS volume: the disk also needs a driver descriptor, a partition map and a SCSI
driver. Those are copied from the start of a disk image that already works on your Mac (opened read-only).
The rest is a new 8 MB HFS volume. --basic is the PREFIX that was given to "mfs.py ... extract".
"""
import argparse
import struct
import sys

from machfs import File, Volume

BS = 512
HFS_BLOCKS = 16384          # 8 MiB


def find_hfs(head):
    """Return (block number of the map entry, first block) of the boot image's HFS partition, or stop."""
    if head[:2] != b"ER":
        sys.exit("boot image: no driver descriptor in block 0; use an image your Mac already boots or mounts from")
    if head[BS:BS + 2] != b"PM":
        sys.exit("boot image: no Apple Partition Map in block 1")
    count = struct.unpack_from(">I", head, BS + 4)[0]
    entries = []
    for n in range(1, count + 1):
        e = head[n * BS:(n + 1) * BS]
        if e[:2] != b"PM":
            sys.exit(f"boot image: partition map entry {n} is damaged")
        entries.append((n, struct.unpack_from(">I", e, 8)[0], e[48:80].split(b"\0")[0]))
    hfs = [e for e in entries if e[2] == b"Apple_HFS"]
    if len(hfs) != 1:
        sys.exit(f"boot image: expected exactly one Apple_HFS partition, found {len(hfs)}")
    n, start, _ = hfs[0]
    if any(s > start for _, s, _ in entries):
        sys.exit("boot image: another partition follows the HFS one; this layout is not supported")
    return n, start


def build(head, rsrc, finf, program):
    entry, hfs_start = find_hfs(head)
    if len(head) < hfs_start * BS:
        sys.exit("boot image: too short to hold its own driver")

    v = Volume()
    v.name = "MS BASIC"
    app = File()
    app.type, app.creator, app.data, app.rsrc = b"APPL", b"MSBB", b"", rsrc
    app.flags = struct.unpack_from(">H", finf, 8)[0] | 0x2000      # hasBundle, so the Finder shows its icon
    v["Microsoft BASIC"] = app
    prog = File()                                                  # creator MSBB: double-click opens it in BASIC
    prog.type, prog.creator, prog.data, prog.rsrc = b"TEXT", b"MSBB", program, b""
    v["Hacker"] = prog
    hfs = v.write(size=HFS_BLOCKS * BS, align=BS, desktopdb=True, bootable=False)

    img = bytearray(head[:hfs_start * BS])
    struct.pack_into(">I", img, 4, hfs_start + HFS_BLOCKS)         # total size in the driver descriptor
    struct.pack_into(">I", img, entry * BS + 12, HFS_BLOCKS)       # partition size
    struct.pack_into(">I", img, entry * BS + 84, HFS_BLOCKS)       # data size
    return bytes(img) + hfs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boot-image", required=True)
    ap.add_argument("--basic", required=True, metavar="PREFIX")
    ap.add_argument("--program", default="hacker_dark.bas")
    ap.add_argument("--out", default="HD30_512.hda")
    a = ap.parse_args()
    with open(a.boot_image, "rb") as f:
        head = f.read(2 * 1024 * 1024)
    with open(a.basic + ".rsrc", "rb") as f:
        rsrc = f.read()
    with open(a.basic + ".finf", "rb") as f:
        finf = f.read()
    with open(a.program, "rb") as f:
        program = f.read().replace(b"\r\n", b"\r").replace(b"\n", b"\r")      # classic Mac line endings
    img = build(head, rsrc, finf, program)
    try:
        with open(a.out, "xb") as f:
            f.write(img)
    except FileExistsError:
        sys.exit(f"{a.out} already exists; delete it or choose another name with --out")
    print(f"wrote {a.out}: {len(img)} bytes")


if __name__ == "__main__":
    main()
