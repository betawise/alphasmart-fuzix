#!/usr/bin/env python3
"""Apply checked-in patches and platforms to a disposable, pinned source tree."""
import argparse,hashlib,io,json,shutil,subprocess,tarfile,tempfile,os
from project import BASE
PIN='776bfc942c0ce3f5b86e4c48848d154a60ff1cb6'

def prepare(target):
    if target not in ('as3000','neo'):raise ValueError(target)
    source=BASE/'upstream/fuzix';dest=BASE/'build'/('fuzix-'+target)
    head=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
    if head!=PIN:raise RuntimeError('FUZIX submodule must be pinned at '+PIN)
    dirty=subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True)
    if dirty:raise RuntimeError('FUZIX submodule is dirty; refusing to ignore local changes')
    patches=[BASE/'patches'/line for line in (BASE/'patches/series').read_text().splitlines() if line and not line.startswith('#')]
    inputs=patches+[p for p in sorted((BASE/'platforms').rglob('*')) if p.is_file()]
    digest=hashlib.sha256(PIN.encode())
    for p in inputs:digest.update(str(p.relative_to(BASE)).encode());digest.update(p.read_bytes())
    stamp={'source':PIN,'inputs':digest.hexdigest()}
    marker=dest/'.alphasmart-source.json'
    if marker.exists() and json.loads(marker.read_text())==stamp:return dest
    dest.parent.mkdir(exist_ok=True)
    # Existing generated trees are replaced only after fresh patch application succeeds.
    with tempfile.TemporaryDirectory(prefix='prepare-',dir=dest.parent)as tmp:
        tree=__import__('pathlib').Path(tmp)/'tree';tree.mkdir()
        archive=subprocess.check_output(['git','-C',str(source),'archive',PIN])
        with tarfile.open(fileobj=io.BytesIO(archive))as tar:tar.extractall(tree)
        for patch in patches:
            subprocess.run(['git','apply','--check',str(patch)],cwd=tree,env={**os.environ,'GIT_CEILING_DIRECTORIES':str(tree.parent)},check=True)
            subprocess.run(['git','apply',str(patch)],cwd=tree,env={**os.environ,'GIT_CEILING_DIRECTORIES':str(tree.parent)},check=True)
        for name,platform in [('as3000','as3000'),('neo','asneo')]:
            shutil.copytree(BASE/'platforms'/name,tree/'Kernel/platform'/('platform-'+platform))
        (tree/'.alphasmart-source.json').write_text(json.dumps(stamp))
        if dest.exists():shutil.rmtree(dest)
        shutil.move(str(tree),dest)
    return dest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('target',choices=['as3000','neo']);a=p.parse_args();print(prepare(a.target))
