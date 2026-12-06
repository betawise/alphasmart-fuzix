#!/usr/bin/env python3
"""Qualify actual SmallROM USB discovery after bypassing a broken validator."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
import asyncio, importlib.util, socket, tempfile
from pathlib import Path
from run import execute
from project import WS

spec=importlib.util.spec_from_file_location('as3000_usb_bridge',WS/'mame-usb/scripts/alphasmart/usbip.py')
bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)

async def exercise(out,port):
    async with asyncio.timeout(65):
        while not (out/'ready').exists(): await asyncio.sleep(.02)
        reader,writer=await asyncio.open_connection('127.0.0.1',port)
        try:
            chip=bridge.Chip(reader,writer)
            await chip.request(7)
            export=bridge.Export(chip)
            await export.discover()
            assert export.device[8:12]==bytes.fromhex('1e0801bd')
            await bridge.probe(export)
            print('PASS replacement-image SmallROM USB 081e:bd01 and Manager 0220 handshake',flush=True)
        finally:
            writer.close();await writer.wait_closed()
            (out/'quit').write_text('quit\n')

async def main():
    with socket.socket()as reserve:
        reserve.bind(('127.0.0.1',0));port=reserve.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix='os-fuzix-usb-')as tmp:
        out=Path(tmp)/'run'
        await asyncio.gather(asyncio.to_thread(execute,'force-recovery',out,port),exercise(out,port))

if __name__=='__main__':asyncio.run(main())
