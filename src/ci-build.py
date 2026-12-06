#!/usr/bin/env python3
"""Build and stage only firmware-free, redistributable CI outputs."""
import argparse,copy,hashlib,io,json,os,shutil,subprocess,sys,tarfile
from pathlib import Path
from project import BASE

def main():
    p=argparse.ArgumentParser();p.add_argument('target',choices=['as3000','neo']);a=p.parse_args()
    env={**os.environ,'ALPHASMART_FUZIX_TARGET':a.target}
    def call(*args):subprocess.run([str(x) for x in args],env=env,check=True,cwd=BASE)
    call(sys.executable,BASE/'src/prepare.py',a.target)
    folder=BASE/('src' if a.target=='as3000' else 'neo')
    call(sys.executable,folder/'build.py')
    call(sys.executable,folder/'userspace.py')
    call(sys.executable,folder/'image.py',*(['--shell'] if a.target=='as3000' else []))
    call(sys.executable,BASE/'tests/check-rom.py',a.target)
    output=BASE/'build'/a.target
    staging=BASE/'build/artifacts'/a.target
    if staging.exists():shutil.rmtree(staging)
    staging.mkdir(parents=True)
    # Explicit allowlist: never collect flash.bin, preserved prefixes, firmware,
    # sessions, the compiler, or the entire build directory.
    files={name:output/name for name in ['fuzix.rom','rom.json','kernel.bin','fuzix.elf','fuzix.ld','root.img','symbols.json']}
    files.update({'LICENSE':BASE/'LICENSE','LIBRARY-COPYING':BASE/'build'/('fuzix-'+a.target)/'Library/COPYING',
                  'UTILITIES-COPYING':BASE/'build'/('fuzix-'+a.target)/'Applications/util/COPYING',
                  'V7-COPYRIGHT':BASE/'build'/('fuzix-'+a.target)/'Applications/V7/COPYRIGHT',
                  'FONT-NOTICES.md':BASE/'neo/LICENSE.md','FIXED-FONT-COPYING':BASE/'neo/fonts/COPYING'})
    for name,source in files.items():shutil.copyfile(source,staging/name)
    manifest={
        'experimental':True,'target':a.target,'vendor_firmware_included':False,
        'standalone_full_flash_image':False,'requires_existing_smallrom':True,
        'rom_load_address':0x420000,
        'rom_end_address':0x500000 if a.target=='as3000' else 0x600000,
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=BASE,text=True).strip(),
        'fuzix_commit':subprocess.check_output(['git','-C',str(BASE/'upstream/fuzix'),'rev-parse','HEAD'],text=True).strip(),
        'compiler':subprocess.check_output([env.get('M68K_ELF_PREFIX',str(BASE/'toolchain/install/bin/m68k-elf-'))+'gcc','--version'],text=True).splitlines()[0],
        'sha256':{n:hashlib.sha256((staging/n).read_bytes()).hexdigest() for n in files},
    }
    # Accompany binary artifacts with the exact public sources, including the
    # pinned submodule; Git archives cannot collect ignored private inputs.
    bundle=staging/'source.tar.gz'
    with tarfile.open(bundle,'w:gz')as combined:
        for repo,revision,prefix in [(BASE,manifest['source_commit'],'source/'),
            (BASE/'upstream/fuzix',manifest['fuzix_commit'],'source/upstream/fuzix/')]:
            archive=subprocess.check_output(['git','-C',str(repo),'archive',revision])
            with tarfile.open(fileobj=io.BytesIO(archive))as source:
                for entry in source:
                    item=copy.copy(entry);item.name=prefix+entry.name
                    combined.addfile(item,source.extractfile(entry) if entry.isfile() else None)
    manifest['sha256']['source.tar.gz']=hashlib.sha256(bundle.read_bytes()).hexdigest()
    (staging/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (staging/'README.txt').write_text('EXPERIMENTAL AlphaSmart FUZIX build outputs.\n\nfuzix.rom is the replacement region only; no vendor firmware.\nLoad address: 0x420000. End address and checksums: rom.json.\nPreserve the existing 0x400000..0x420000 recovery prefix unchanged.\nCPU big-endian bytes, not emulator byte-swapped.\nThis is not a whole-chip image or a vendor updater package.\nThe ROM boots via the preserved SmallROM; no hardware installer is provided.\nThe source archive includes component notices, including ue public-domain notices.\nRuntime emulator tests require separately supplied private firmware.\nSource: https://github.com/betawise/alphasmart-fuzix/tree/'+manifest['source_commit']+'\nExact public project and upstream sources accompany this artifact in source.tar.gz.\nUpstream source is pinned by the submodule in that commit.\nComponent licenses and notices in the source tree remain applicable.\n')
    print('PASS firmware-free CI build:',a.target,'->',staging)

if __name__=='__main__':main()
