"""Firmware-free replacement ROM format and private fixture composition.

All addresses are CPU byte addresses; ranges are half-open. The ROM begins
after the preserved 128 KiB prefix, not at the base of the physical flash.
"""
import hashlib,json,struct

FLASH_BASE=0x400000
ROM_BASE=0x420000
PRESERVE_SIZE=ROM_BASE-FLASH_BASE
LAYOUT={
 'as3000':dict(end=0x500000,root=0x440000,root_end=0x4e0000,validator=0x4e0000,
               records=[0x4fff80],version=0x0301,identity=b'System 3          '),
 'neo':dict(end=0x600000,root=0x480000,root_end=0x5e0000,validator=0x5e0000,
            records=[0x44ff80,0x46ff80,0x5fff80],version=0x0311,identity=b'System 3 Neo      '),
}

def record(target,validator_entry):
    """Generate the documented SmallROM ABI, without a vendor template."""
    layout=LAYOUT[target]
    result=bytearray(b'\xff'*128)
    result[:0x28]=bytes.fromhex('4e71')*20
    for offset,address in [(0,ROM_BASE),(0x12,ROM_BASE),(0x18,ROM_BASE),(0x22,validator_entry)]:
        result[offset:offset+6]=b'\x4e\xf9'+struct.pack('>I',address)
    struct.pack_into('>H',result,0x44,layout['version'])
    assert len(layout['identity'])==18
    result[0x46:0x59]=layout['identity']+b'\0'
    label=b'AlphaSmart FUZIX experimental\0'
    result[0x59:0x59+len(label)]=label
    return bytes(result)

def write_rom(out,target,kernel,root,validator,validator_entry,config=None):
    layout=LAYOUT[target]
    data=bytearray(b'\xff'*(layout['end']-ROM_BASE));regions=[]
    def put(name,address,payload,allocation_end):
        if not (ROM_BASE<=address<=allocation_end<=layout['end'] and len(payload)<=allocation_end-address):
            raise ValueError(name+' exceeds ROM allocation')
        if any(address<r['address']+r['size'] and r['address']<address+len(payload) for r in regions):
            raise ValueError('ROM overlap: '+name)
        offset=address-ROM_BASE;data[offset:offset+len(payload)]=payload
        regions.append(dict(name=name,address=address,offset=offset,size=len(payload),
                            sha256=hashlib.sha256(payload).hexdigest()))
    if len(root)!=layout['root_end']-layout['root']:raise ValueError('incorrect root filesystem size')
    put('kernel',ROM_BASE,kernel,0x440000)
    put('root',layout['root'],root,layout['root_end'])
    # Keep validator code clear of the final admission record.
    if not (layout['validator']<=validator_entry<layout['validator']+len(validator)):
        raise ValueError('validator entry outside its code')
    put('validator',layout['validator'],validator,layout['records'][-1])
    if target=='neo':
        if config is None or len(config)!=16:raise ValueError('Neo requires a 16-byte boot configuration')
        put('boot-config',0x47ff00,config,0x480000)
    elif config is not None:raise ValueError('unexpected boot configuration')
    for address in layout['records']:
        put('admission-'+hex(address),address,record(target,validator_entry),address+128)
    metadata=dict(format='alphasmart-fuzix-rom-v1',target=target,experimental=True,
                  byte_order='big-endian CPU bytes; not emulator byte-swapped',
                  load_address=ROM_BASE,end_address=layout['end'],size=len(data),
                  preserve=[dict(address=FLASH_BASE,end_address=ROM_BASE)],
                  vendor_firmware_included=False,standalone_full_flash_image=False,
                  requires_existing_smallrom=True,validator_entry=validator_entry,
                  sha256=hashlib.sha256(data).hexdigest(),regions=regions)
    (out/'fuzix.rom').write_bytes(data)
    (out/'rom.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(f'ROM: {target} {len(data)} bytes at {ROM_BASE:06X}..{layout["end"]:06X}; no vendor firmware')

def load_rom(out,target):
    metadata=json.loads((out/'rom.json').read_text());payload=(out/'fuzix.rom').read_bytes()
    if (metadata.get('format')!='alphasmart-fuzix-rom-v1' or metadata.get('target')!=target
        or metadata.get('load_address')!=ROM_BASE or metadata.get('end_address')!=LAYOUT[target]['end']
        or metadata.get('size')!=len(payload) or len(payload)!=LAYOUT[target]['end']-ROM_BASE
        or metadata.get('vendor_firmware_included') is not False
        or metadata.get('preserve')!=[dict(address=FLASH_BASE,end_address=ROM_BASE)]
        or metadata.get('sha256')!=hashlib.sha256(payload).hexdigest()):
        raise ValueError('invalid ROM manifest or checksum')
    return payload

def compose_fixture(prefix,out,target):
    """Private test input only: retain recovery bytes supplied by the caller."""
    if len(prefix)!=PRESERVE_SIZE:raise ValueError('recovery prefix must be exactly 128 KiB')
    return bytearray(prefix+load_rom(out,target))
