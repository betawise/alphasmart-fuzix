#!/usr/bin/env python3
"""Recheck recovery facts from original binaries; no retained disassembly."""
import subprocess
from fixtures import AS_FIRMWARE as FIRMWARE, stock_as3000 as stock

def main():
    stock()  # Enforce both original package hashes.
    s=(FIRMWARE/'SMALLOS3KROM.OS3KOS').read_bytes()
    full=(FIRMWARE/'OS3KROM.OS3KOS').read_bytes()
    assert s[:8]==bytes.fromhex('0003fff00040042a')
    assert s[0xbd8:0xbde]==bytes.fromhex('4eb9004fff98')
    assert s[0xb02:0xb08]==bytes.fromhex('4eb9004fffa2')
    assert s[0xafc:0xb02]==bytes.fromhex('0c4703006308')
    assert s[0x37c8:0x37db]==b'System 3          \0'
    assert s[0x36e6:0x36eb]==bytes.fromhex('3a3d7f303a')
    assert full[0x3ffc4:0x3ffc6]==bytes.fromhex('0301')
    assert full[0x3ffc6:0x3ffd9]==s[0x37c8:0x37db]
    expected={0:0x40270a,2:0x40275a,7:0x402940,8:0x40292c,9:0x402976,
              10:0x402792,11:0x4027a4,22:0x402600,23:0x402614,24:0x4025f4,25:0x402954}
    actual={}
    for i,command in enumerate(s[0x25e8:0x25f3]):
        pos=0x25d2+2*(10-i)
        actual[command]=0x4025d2+int.from_bytes(s[pos:pos+2],'big',signed=True)
    assert actual==expected
    print('PASS original hashes, reset vectors, identity/NUL, strict version gate, validator/entry, password, command dispatch')
    for code,addr in actual.items(): print(f'command {code:02X}: {addr:06X}')
    for name,base,start,end in [('SMALLOS3KROM.OS3KOS',0x400000,0x400a90,0x400b12),
                                ('OS3KROM.OS3KOS',0x4c0000,0x4c332e,0x4c3358)]:
        subprocess.run(['m68k-linux-gnu-objdump','-D','-b','binary','-m','m68k:68000',
                        '--adjust-vma='+hex(base),'--start-address='+hex(start),
                        '--stop-address='+hex(end),str(FIRMWARE/name)],check=True)

if __name__=='__main__':main()
