#!/usr/bin/env python3
"""Print the driver descriptor and Apple Partition Map of a disk image: python3 apm.py IMAGE"""
import struct, sys
def be16(b,o): return struct.unpack_from(">H",b,o)[0]
def be32(b,o): return struct.unpack_from(">I",b,o)[0]

def parse(path, bs=512):
    with open(path,"rb") as f: b=f.read(2*1024*1024)   # the map is at the very start
    sig=be16(b,0)
    print(f"Block0 sig={sig:#06x} ('ER'=0x4552)")
    sbBlkSize=be16(b,2); sbBlkCount=be32(b,4)
    sbDevType=be16(b,8); sbDevId=be16(b,10)
    sbDrvrCount=be16(b,80)
    print(f"  sbBlkSize={sbBlkSize} sbBlkCount={sbBlkCount} devType={sbDevType} devId={sbDevId} drvrCount={sbDrvrCount}")
    # driver descriptor entries start at offset 82: each 8 bytes: ddBlock(4) ddSize(2) ddType(2)
    o=82
    for i in range(sbDrvrCount):
        ddBlock=be32(b,o); ddSize=be16(b,o+4); ddType=be16(b,o+6)
        print(f"  driver[{i}] ddBlock={ddBlock} ddSize(blks512)={ddSize} ddType={ddType:#06x}")
        o+=8
    print("Partition entries:")
    pm=1
    n=1
    while True:
        base=pm*bs
        if base+136>len(b): print("  (ran past loaded head)"); break
        psig=be16(b,base)
        if psig!=0x504D:
            print(f"  block {pm}: sig={psig:#06x} not 'PM' -> stop")
            break
        pmMapBlkCnt=be32(b,base+4)
        pmPyPartStart=be32(b,base+8)
        pmPartBlkCnt=be32(b,base+12)
        pmPartName=b[base+16:base+48].split(b"\0")[0].decode("mac_roman","replace")
        pmParType=b[base+48:base+80].split(b"\0")[0].decode("mac_roman","replace")
        pmLgDataStart=be32(b,base+80)
        pmDataCnt=be32(b,base+84)
        pmPartStatus=be32(b,base+88)
        pmLgBootStart=be32(b,base+92)
        pmBootSize=be32(b,base+96)
        pmBootAddr=be32(b,base+100)
        pmBootEntry=be32(b,base+108)
        pmBootChecksum=be32(b,base+116)
        pmProcessor=b[base+120:base+136].split(b"\0")[0].decode("mac_roman","replace")
        print(f"  [{n}] blk{pm} mapBlkCnt={pmMapBlkCnt} start={pmPyPartStart} count={pmPartBlkCnt} "
              f"name={pmPartName!r} type={pmParType!r}")
        print(f"       status={pmPartStatus:#010x} boot(start={pmLgBootStart} size={pmBootSize} "
              f"addr={pmBootAddr:#x} entry={pmBootEntry:#x} cksum={pmBootChecksum:#x}) proc={pmProcessor!r} "
              f"dataStart={pmLgDataStart} dataCnt={pmDataCnt}")
        if n>=pmMapBlkCnt: break
        pm+=1; n+=1
    return b

if __name__=="__main__":
    if len(sys.argv)!=2: sys.exit(__doc__)
    parse(sys.argv[1])
