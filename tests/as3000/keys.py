"""Independently authored physical input fixture, not read from the port.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))

Column/bit coordinates follow the AS3000 emulator's physical keyboard wiring.
Expected uppercase letters use Shift, including K and Z where the emulator's
natural-keyboard PORT_CHAR annotations contain lowercase duplicates.
"""
LETTERS={
 'a':(12,2),'b':(13,7),'c':(10,6),'d':(10,2),'e':(10,3),'f':(13,2),
 'g':(13,1),'h':(15,1),'i':(0,3),'j':(15,2),'k':(0,2),'l':(2,2),
 'm':(15,6),'n':(15,7),'o':(2,3),'p':(3,3),'q':(12,3),'r':(13,3),
 's':(11,2),'t':(13,0),'u':(15,3),'v':(13,6),'w':(11,3),'x':(11,6),
 'y':(15,0),'z':(12,6)
}

def keymap():
    out={}
    for c,(col,bit) in LETTERS.items():
        out[c]={'col':col,'mask':1<<bit,'shift':False}
        out[c.upper()]={'col':col,'mask':1<<bit,'shift':True}
        out[chr(ord(c)&31)]={'col':col,'mask':1<<bit,'shift':False,'ctrl':True}
    for c,col,bit,shift in [(' ',9,7,False),('/',3,7,False),('_',0,4,True),
                          ('>',2,6,True),('.',2,6,False),('-',3,4,False),
                          ('\r',9,6,False),('\b',9,0,False)]:
        out[c]={'col':col,'mask':1<<bit,'shift':shift}
    return out
