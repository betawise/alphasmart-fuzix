#!/usr/bin/env python3
"""Check stack selection, immutable upstream, and atomic patch failure."""
import inspect,os,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import prepare as preparation

def main():
    source=ROOT/'upstream/fuzix'
    before=subprocess.check_output(['git','-C',str(source),'status','--porcelain'])
    assert before==b'','submodule must start clean'
    prefix=os.environ.get('M68K_ELF_PREFIX',str(ROOT/'toolchain/install/bin/m68k-elf-'))
    for target,platform,size in [('as3000','as3000',1024),('neo','asneo',2048)]:
        tree=preparation.prepare(target);kernel=tree/'Kernel';plat=kernel/'platform'/('platform-'+platform)
        subprocess.run(['make','-C',str(kernel),'TARGET='+platform,'VERSION=0.5','SUBVERSION='+platform,'include/sysinfoblk.h','build'],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        flags=['-I'+str(plat),'-I'+str(kernel/'cpu-68000'),'-I'+str(kernel/'include')]
        c=subprocess.check_output([prefix+'gcc','-E','-dM','-x','c',*flags,'-include','kernel.h','-'],input=b'').decode()
        asm=subprocess.check_output([prefix+'gcc','-E','-dM',*flags,'crt0.S'],cwd=plat).decode()
        assert f'#define CONFIG_STACKSIZE {size}' in c
        assert f'#define CONFIG_STACKSIZE {size}' in asm
        assert '#define UBLOCK_SIZE CONFIG_STACKSIZE' in asm
        (ROOT/'build'/target).mkdir(parents=True,exist_ok=True)
        subprocess.run([prefix+'gcc','-m68000',*flags,'-c',str(ROOT/'src/abi.c'),'-o',str(ROOT/'build'/target/'abi-check.o')],check=True)
        print('PASS',target,'single C/assembly stack definition:',size)
    # A rejected patch must not replace a previously prepared tree.
    original_base=preparation.BASE;original_run=preparation.subprocess.run
    with tempfile.TemporaryDirectory(prefix='patch-failure-',dir=ROOT/'build')as tmp:
        root=Path(tmp);(root/'upstream').mkdir();(root/'upstream/fuzix').symlink_to(source,target_is_directory=True)
        shutil.copytree(ROOT/'platforms',root/'platforms');(root/'patches').mkdir()
        (root/'patches/series').write_text('bad.patch\n')
        (root/'patches/bad.patch').write_text('diff --git a/no-such-file b/no-such-file\n--- a/no-such-file\n+++ b/no-such-file\n@@ -1 +1 @@\n-old\n+new\n')
        dest=root/'build/fuzix-as3000';dest.mkdir(parents=True);(dest/'sentinel').write_text('keep')
        preparation.BASE=root
        def quiet(*args,**kwargs):
            kwargs['stderr']=subprocess.PIPE
            return original_run(*args,**kwargs)
        preparation.subprocess.run=quiet
        try:
            try:preparation.prepare('as3000')
            except subprocess.CalledProcessError:pass
            else:raise AssertionError('invalid patch accepted')
            assert (dest/'sentinel').read_text()=='keep'
        finally:preparation.BASE=original_base;preparation.subprocess.run=original_run
    assert subprocess.check_output(['git','-C',str(source),'status','--porcelain'])==before
    print('PASS rejected patch preserves old build tree; upstream remains clean')
if __name__=='__main__':main()
