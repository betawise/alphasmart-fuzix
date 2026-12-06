"""Shared paths; upstream is immutable and each target builds separately."""
import os
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
TARGET=os.environ.get('ALPHASMART_FUZIX_TARGET','as3000')
if TARGET not in ('as3000','neo'):raise ValueError('unknown target '+TARGET)
BUILD=BASE/'build'/TARGET
UP=BASE/'build'/('fuzix-'+TARGET)
WS=Path(os.environ.get('ALPHASMART_WORKSPACE',str(BASE.parent))).resolve()
