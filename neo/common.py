from pathlib import Path
import sys,subprocess,os
BASE=Path(__file__).resolve().parents[1]
WS=Path(os.environ.get('ALPHASMART_WORKSPACE',str(BASE.parent))).resolve()
sys.path.append(str(BASE/'src'))
UP=BASE/'build/fuzix-neo'
def run(*args,**kw):subprocess.run([str(a) for a in args],check=True,**kw)
OUT=BASE/'build/neo'
BUILD=OUT
FW=WS/'Ghidra/Alphasmart Neo/SmartApplets'
PREFIX=os.environ.get('M68K_ELF_PREFIX',str(BASE/'toolchain/install/bin/m68k-elf-'))
MODES={'medium':(6,8),'small':(5,7),'tiny':(4,6),'large':(12,16)}

def font_rows(path):
    """ASCII cells from baseline-positioned BDFs, top to bottom, MSB first."""
    lines=iter(path.read_text().splitlines());glyphs={};ascent=0
    for line in lines:
        f=line.split()
        if not f:continue
        if f[0]=='FONT_ASCENT':ascent=int(f[1])
        if f[0]!='STARTCHAR':continue
        props={}
        for line in lines:
            f=line.split()
            if f[0]=='BITMAP':break
            props[f[0]]=f[1:]
        w,h,x,b=map(int,props['BBX']);data=[int(next(lines),16) for _ in range(h)]
        assert next(lines)=='ENDCHAR'
        code=int(props['ENCODING'][0]);glyphs[code]=(w,h,x,b,data)
    width,height=map(int,path.stem.split('x'))
    result=[]
    for code in range(32,127):
        w,h,x,b,data=glyphs[code];cell=[0]*height;top=ascent-b-h
        for y,v in enumerate(data):
            for xx in range(w):
                if v&(1<<(((w+7)//8)*8-1-xx)):
                    assert 0<=x+xx<width and 0<=top+y<height
                    cell[top+y]|=0x80>>(x+xx)
        result.extend(cell)
    return result
