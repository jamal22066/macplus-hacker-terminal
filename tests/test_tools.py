"""Round trip on made-up disks: no Apple or Microsoft code is needed. Run: python3 -m unittest discover tests"""
import contextlib
import io
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402
import mfs  # noqa: E402
from machfs import Volume  # noqa: E402


def fake_boot_head(start=96):
    h = bytearray(start * 512)
    h[0:2] = b"ER"
    for n, (first, size, kind) in enumerate([(1, 63, b"Apple_partition_map"), (64, 32, b"Apple_Driver43"),
                                             (start, 1000, b"Apple_HFS")], 1):
        o = n * 512
        h[o:o + 2] = b"PM"
        struct.pack_into(">III", h, o + 4, 3, first, size)
        h[o + 48:o + 48 + len(kind)] = kind
    h[64 * 512:96 * 512] = b"DRIVER!!" * (32 * 64)
    return bytes(h)


def fake_mfs(rsrc):
    d = bytearray(400 * 1024)
    struct.pack_into(">H", d, 1024, 0xD2D7)
    struct.pack_into(">HHHHIIHIH", d, 1024 + 12, 1, 4, 12, 391, 1024, 8192, 16, 2, 0)
    d[1060:1065] = b"\x04Test"
    chain = {2: 5, 5: 3, 3: 1}                       # deliberately scattered, to test the 12-bit block map
    for blk, nxt in chain.items():
        bit = (blk - 2) * 12
        o = 1088 + bit // 8
        if bit % 8 == 0:
            d[o], d[o + 1] = nxt >> 4, (nxt & 15) << 4 | d[o + 1] & 15
        else:
            d[o], d[o + 1] = d[o] & 0xF0 | nxt >> 8, nxt & 255
    for i, blk in enumerate(chain):
        part = rsrc[i * 1024:(i + 1) * 1024]
        p = 16 * 512 + (blk - 2) * 1024
        d[p:p + len(part)] = part
    e = 4 * 512
    d[e] = 0x80
    d[e + 2:e + 10] = b"APPLMSBB"
    struct.pack_into(">HII", d, e + 32, 2, len(rsrc), 3072)
    d[e + 50:e + 54] = b"\x03App"
    return bytes(d)


class Tools(unittest.TestCase):
    RSRC = bytes(range(256)) * 10 + b"end"

    def test_mfs_follows_a_scattered_file(self):
        with contextlib.redirect_stdout(io.StringIO()):
            info = mfs.parse_mfs(fake_mfs(self.RSRC))
        f, = info["files"]
        self.assertEqual((f["name"], f["creator"]), ("App", b"MSBB"))
        self.assertEqual(info["read_fork"](f["rStart"], f["rLen"]), self.RSRC)

    def test_image_holds_driver_and_both_files(self):
        head = fake_boot_head()
        img = build.build(head, self.RSRC, b"APPLMSBB" + bytes(8), b"10 END\r")
        self.assertEqual(len(img), (96 + build.HFS_BLOCKS) * 512)
        self.assertEqual(struct.unpack_from(">I", img, 4)[0], 96 + build.HFS_BLOCKS)
        self.assertEqual(struct.unpack_from(">I", img, 3 * 512 + 12)[0], build.HFS_BLOCKS)
        self.assertEqual(img[64 * 512:96 * 512], head[64 * 512:96 * 512])
        v = Volume()
        v.read(img[96 * 512:])
        self.assertEqual(v["Microsoft BASIC"].rsrc, self.RSRC)
        self.assertEqual(v["Hacker"].data, b"10 END\r")

    def test_refuses_a_disk_without_a_driver(self):
        with self.assertRaises(SystemExit):
            build.find_hfs(bytes(96 * 512))


if __name__ == "__main__":
    unittest.main()
