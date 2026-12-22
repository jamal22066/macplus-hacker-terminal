#!/usr/bin/env python3
"""List and extract files from a DiskCopy 4.2 image of a 400K MFS floppy.

MFS is the flat file system of the first Macintosh floppies, before HFS.

    python3 mfs.py FLOPPY.dsk                          list the files
    python3 mfs.py FLOPPY.dsk extract "NAME" PREFIX    write PREFIX.data, PREFIX.rsrc and PREFIX.finf
"""
import struct, sys

def be16(b,o): return struct.unpack_from(">H",b,o)[0]
def be32(b,o): return struct.unpack_from(">I",b,o)[0]

def load_dc42(path):
    raw=open(path,"rb").read()
    namelen=raw[0]
    name=raw[1:1+namelen].decode("mac_roman","replace")
    dataSize=be32(raw,64); tagSize=be32(raw,68)
    fmt=raw[80]; priv=be16(raw,82)
    print(f"DiskCopy: name={name!r} dataSize={dataSize} tagSize={tagSize} fmt={fmt} magic={priv:#06x}")
    data=raw[84:84+dataSize]
    return data

def parse_mfs(data):
    # boot blocks = 1024 bytes; MDB at byte 1024
    mdb=1024
    sig=be16(data,mdb)
    print(f"MDB sig={sig:#06x} (MFS=0xd2d7)")
    assert sig==0xD2D7, "not MFS"
    drNmFls=be16(data,mdb+12)
    drDirSt=be16(data,mdb+14)
    drBlLen=be16(data,mdb+16)
    drNmAlBlks=be16(data,mdb+18)
    drAlBlkSiz=be32(data,mdb+20)
    drClpSiz=be32(data,mdb+24)
    drAlBlSt=be16(data,mdb+28)
    drNxtFNum=be32(data,mdb+30)
    drFreeBks=be16(data,mdb+34)
    vnlen=data[mdb+36]
    vn=data[mdb+37:mdb+37+vnlen].decode("mac_roman","replace")
    print(f"vol={vn!r} nFiles={drNmFls} dirStart={drDirSt} dirLen={drBlLen} "
          f"nAlBlks={drNmAlBlks} alBlkSiz={drAlBlkSiz} alBlSt={drAlBlSt} free={drFreeBks}")
    # Volume Allocation Block Map: begins at mdb+64 (byte 1024+64=1088). 12-bit entries, index from 2.
    vabm_off=mdb+64
    def alloc_entry(n):
        # n is allocation block number (>=2); entries indexed starting at 2
        idx=n-2
        bit=idx*12
        byteoff=vabm_off+(bit//8)
        if bit%8==0:
            return (data[byteoff]<<4)|(data[byteoff+1]>>4)
        else:
            return ((data[byteoff]&0x0F)<<8)|data[byteoff+1]
    def read_fork(startblk, loglen):
        if startblk==0 or loglen==0: return b""
        out=bytearray()
        blk=startblk
        guard=0
        while True:
            guard+=1
            if guard>drNmAlBlks+4: raise RuntimeError("alloc chain loop")
            phys=(drAlBlSt*512)+(blk-2)*drAlBlkSiz
            out+=data[phys:phys+drAlBlkSiz]
            nxt=alloc_entry(blk)
            if nxt==1: break      # last block
            if nxt==0: break      # free (shouldn't happen mid-chain)
            blk=nxt
        return bytes(out[:loglen])
    # File directory
    files=[]
    diroff=drDirSt*512
    end=(drDirSt+drBlLen)*512
    o=diroff
    while o < end:
        flags=data[o]
        if flags & 0x80 == 0:
            # unused entry -> advance to next block boundary? MFS: entries packed; a 0 flag = end of entries in this block
            # move to next logical block
            o=((o//512)+1)*512
            continue
        # Finder info 16 bytes at o+2: type(4) creator(4)
        ftype=data[o+2:o+6]; creator=data[o+6:o+10]
        flFlNum=be32(data,o+18)
        flStBlk=be16(data,o+22)
        flLgLen=be32(data,o+24)
        flPyLen=be32(data,o+28)
        flRStBlk=be16(data,o+32)
        flRLgLen=be32(data,o+34)
        flRPyLen=be32(data,o+38)
        namelen=data[o+50]
        fname=data[o+51:o+51+namelen].decode("mac_roman","replace")
        ent=dict(name=fname,type=ftype,creator=creator,
                 dStart=flStBlk,dLen=flLgLen,rStart=flRStBlk,rLen=flRLgLen,
                 finder=data[o+2:o+18])
        files.append(ent)
        # entry length: fixed 51 + namelen, padded to even
        entlen=51+namelen
        if entlen%2: entlen+=1
        o+=entlen
    for f in files:
        print(f"  FILE {f['name']!r:30} type={f['type']!r} creator={f['creator']!r} "
              f"data={f['dLen']}@{f['dStart']} rsrc={f['rLen']}@{f['rStart']}")
    return dict(files=files, read_fork=read_fork, vol=vn)

if __name__=="__main__":
    if len(sys.argv)<2: sys.exit(__doc__)
    data=load_dc42(sys.argv[1])
    info=parse_mfs(data)
    if len(sys.argv)>3 and sys.argv[2]=="extract":
        want=sys.argv[3]; outpfx=sys.argv[4]
        rf=info["read_fork"]
        for f in info["files"]:
            if f["name"]==want:
                dfork=rf(f["dStart"],f["dLen"])
                rfork=rf(f["rStart"],f["rLen"])
                open(outpfx+".data","wb").write(dfork)
                open(outpfx+".rsrc","wb").write(rfork)
                open(outpfx+".finf","wb").write(f["finder"])
                print(f"extracted {want!r}: data={len(dfork)} rsrc={len(rfork)} "
                      f"type={f['type']!r} creator={f['creator']!r} finf={len(f['finder'])}")
                break
        else:
            sys.exit(f"not found: {want}")
