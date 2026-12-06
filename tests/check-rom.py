#!/usr/bin/env python3
"""Verify public ROM bounds, generated ABI records and preserved-prefix composition."""
import argparse,hashlib,json,struct,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from rom import compose_fixture,load_rom


def verify(target):
    out=ROOT/'build'/target
    # Independent constants for the established SmallROM admission contract.
    if target=='as3000':
        end,root,root_end,records,version,identity=0x500000,0x440000,0x4e0000,[0x4fff80],0x0301,b'System 3          \0'
    else:
        end,root,root_end,records,version,identity=0x600000,0x480000,0x5e0000,[0x44ff80,0x46ff80,0x5fff80],0x0311,b'System 3 Neo      \0'
    payload=load_rom(out,target);metadata=json.loads((out/'rom.json').read_text())
    assert len(payload)==end-0x420000
    assert metadata['standalone_full_flash_image'] is False and metadata['requires_existing_smallrom'] is True
    def data(address,size):return payload[address-0x420000:address-0x420000+size]
    kernel=(out/'kernel.bin').read_bytes();filesystem=(out/'root.img').read_bytes()
    assert data(0x420000,len(kernel))==kernel
    assert len(filesystem)==root_end-root and data(root,len(filesystem))==filesystem
    validator=(out/'validator.bin').read_bytes();assert data(root_end,len(validator))==validator
    entry=metadata['validator_entry'];assert root_end<=entry<root_end+len(validator)
    symbols=subprocess.check_output(['m68k-linux-gnu-nm',str(out/'validator.elf')],text=True)
    assert any(int(line.split()[0],16)==entry and line.split()[-1]==('validate_kernel' if target=='as3000' else 'validate_entry') for line in symbols.splitlines() if len(line.split())==3)
    for address in records:
        record=data(address,128)
        assert struct.unpack_from('>H',record,0x44)[0]==version
        assert record[0x46:0x59]==identity
        assert record[0x59:].startswith(b'AlphaSmart FUZIX experimental\0')
        for offset,destination in [(0,0x420000),(0x12,0x420000),(0x18,0x420000),(0x22,entry)]:
            assert record[offset:offset+6]==b'\x4e\xf9'+struct.pack('>I',destination)
    covered=bytearray(len(payload))
    for region in metadata['regions']:
        address,offset,size=region['address'],region['offset'],region['size']
        assert address==offset+0x420000 and 0<=offset<=len(payload)-size
        assert not any(covered[offset:offset+size]),'overlapping ROM regions'
        covered[offset:offset+size]=b'\x01'*size
        assert hashlib.sha256(payload[offset:offset+size]).hexdigest()==region['sha256']
    assert all(c or byte==255 for c,byte in zip(covered,payload)),'non-erased bytes outside owned regions'
    # No vendor fixture is needed to prove preservation and address mapping.
    prefix=bytes(range(256))*512
    fixture=compose_fixture(prefix,out,target)
    assert fixture[:0x20000]==prefix and fixture[0x20000:]==payload and len(fixture)==end-0x400000
    try:compose_fixture(prefix[:-1],out,target)
    except ValueError:pass
    else:raise AssertionError('incorrect recovery prefix size accepted')
    with tempfile.TemporaryDirectory(prefix='rom-check-')as tmp:
        tmp=Path(tmp);(tmp/'rom.json').write_bytes((out/'rom.json').read_bytes())
        damaged=bytearray(payload);damaged[0x100]^=1;(tmp/'fuzix.rom').write_bytes(damaged)
        try:load_rom(tmp,target)
        except ValueError:pass
        else:raise AssertionError('corrupted ROM accepted')
    try:load_rom(out,'neo' if target=='as3000' else 'as3000')
    except ValueError:pass
    else:raise AssertionError('wrong target accepted')
    print('PASS',target,'ROM range, generated admission records, region hashes and prefix preservation')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('target',choices=['as3000','neo','all'],default='all',nargs='?');a=p.parse_args()
    for target in (['as3000','neo'] if a.target=='all' else [a.target]):verify(target)
