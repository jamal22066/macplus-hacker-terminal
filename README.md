# Macintosh Plus "Hacker" terminal

Turns a 1986 Macintosh Plus into a display piece: it powers on and goes straight to a scrolling, movie-style
"hacker" terminal, white on black.

<img src="images/terminal.jpg" alt="A Macintosh Plus running the terminal, white text on black" width="520">

The program is written in Microsoft BASIC 2.0. The Python scripts build a hard-disk image for it on Linux, with no
emulator, and a [BlueSCSI](https://bluescsi.com) presents that image to the Mac.

It runs on a real Macintosh Plus with System 7.5.5 and a BlueSCSI. The scripts were tidied up for this repository
afterwards; for the same input they build the same files and disk layout as the originals.

| The BlueSCSI on the back | The simpler black-on-white version |
|---|---|
| <img src="images/bluescsi.jpg" alt="A BlueSCSI plugged into the SCSI port" width="330"> | <img src="images/light-version.jpg" alt="The black-on-white version running" width="330"> |

## What you need

- A Macintosh Plus that already boots from a BlueSCSI, and that boot disk's image file
- Your own copy of Microsoft BASIC 2.0 for the Macintosh, as a DiskCopy 4.2 image of the 400K floppy
- Python 3

**This repository contains no Microsoft or Apple software.** You supply Microsoft BASIC, and the disk driver is
copied from your own boot disk image. The images you build contain both, so don't share them.

## Build it

```sh
python3 -m venv venv && venv/bin/pip install -r requirements.txt

# 1. See what is on the floppy, then extract the BASIC application
venv/bin/python mfs.py MSBASIC.dsk
venv/bin/python mfs.py MSBASIC.dsk extract 'Microsoft BASIC (b)' msbasic

# 2. Build the disk image (your boot image is only read, never changed)
venv/bin/python build.py --boot-image HD00_512.hda --basic msbasic --program hacker_dark.bas --out HD30_512.hda
```

Copy `HD30_512.hda` to the BlueSCSI's SD card. The name makes it SCSI ID 3, so pick another number if that ID is
taken. Back up the card first.

On the Mac, open the new **MS BASIC** disk and double-click **Hacker**. To start it at power-on, make an alias of
Hacker and put it in **System Folder > Startup Items**. Press any key to stop it.

## Files

| File | Purpose |
|---|---|
| `hacker_dark.bas` | The program, white on black |
| `hacker_light.bas` | Simpler version, black on white |
| `mfs.py` | Lists and extracts files from MFS floppies, the format used before HFS |
| `build.py` | Builds the disk image |
| `apm.py` | Prints a disk image's Apple Partition Map, for troubleshooting |
| `tests/` | Tests on made-up disks: `venv/bin/python -m unittest discover tests` |

## Things learned the hard way

- **A bare HFS volume will not mount.** The Mac Plus needs a driver descriptor, a partition map and a SCSI driver at
  the start of the disk.
- **`HEX$` overflows above 32767** in this BASIC, so the fake address counter stays below 32000.
- **White on black** comes from `CALL TEXTMODE(4)`, which draws spaces as solid black. Every line is padded with
  spaces to fill the row.
- **Do not use `CALL BACKPAT`.** It crashed the Mac with an address error, and `ON ERROR` cannot catch that.
- **The menu bar stays.** The program tries to hide it with `POKE 2986,0` and `POKE 2987,0`, but that had no effect
  on the real machine. The photo also shows thin white edges at the right and bottom.
- **BlueSCSI Wi-Fi networking got in the way.** With the emulated DaynaPORT network adapter enabled, adding another
  disk made the Mac hang at the blinking question mark. Disabling the network adapter fixed it.
- **It is a one-bit screen.** Green text needs a green gel over the glass.

## License

[MIT](LICENSE) for the code in this repository. Macintosh is a trademark of Apple Inc. and Microsoft is a trademark
of Microsoft Corporation. This project is not affiliated with either.
