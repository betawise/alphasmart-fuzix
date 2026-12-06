"""Private emulator fixtures only; never imported by ROM construction or CI.

The original packages remain external test inputs. Only their unchanged prefix
is combined with the independently generated public ROM in disposable media.
"""
import hashlib,struct
from project import BASE,WS
from rom import compose_fixture
AS_FIRMWARE=WS/'Ghidra/Alphasmart 3000/SmartApplets'
NEO_FIRMWARE=WS/'Ghidra/Alphasmart Neo/SmartApplets'

def stock_as3000():
    small=(AS_FIRMWARE/'SMALLOS3KROM.OS3KOS').read_bytes()
    system=(AS_FIRMWARE/'OS3KROM.OS3KOS').read_bytes()
    assert hashlib.sha256(small).hexdigest()=='479adbe2f873da053046a749f95d2c86eeada23df442237a613b09e9780fd874'
    assert hashlib.sha256(system).hexdigest()=='732dca63399d883071ce41cc07ad352fa19c506b7b8c307ace16d5c53e6f8708'
    f=bytearray(b'\xff'*0x100000)
    f[:len(small)]=small
    f[0x4000:0x7bf0]=system[0x40000:0x43bf0]
    f[0xc0000:]=system[:0x40000]
    return f

def stock_neo():
    small=(NEO_FIRMWARE/'smallos3kneorom.os3kos').read_bytes();system=(NEO_FIRMWARE/'os3kneorom.os3kos').read_bytes()
    assert hashlib.sha256(small).hexdigest()=='6402c40878ba28747642ce474361b1596555b2a1f137db79c7ea8bb5b35a9523'
    assert hashlib.sha256(system).hexdigest()=='32fe55bb50c1b58326bd303f14973b8402ddf8bf6662b210e4d5e9f931c7e6c0'
    f=bytearray(b'\xff'*0x200000);f[:len(small)]=small;src=0
    for pos in range(0x50,0x70,8):
        addr,size=struct.unpack_from('>II',system,pos)
        if not addr and not size:break
        size=(size+1023)&~1023;off=addr-0x400000
        assert 0<=off<=len(f)-size and src+size<=len(system)
        f[off:off+size]=system[src:src+size];src+=size
    return f

def as3000_flash():
    return compose_fixture(stock_as3000()[:0x20000],BASE/'build/as3000','as3000')

def neo_flash():
    return compose_fixture(stock_neo()[:0x20000],BASE/'build/neo','neo')
