from pathlib import Path
"""Regression check for actual timestamp unit conversion, independent of outcomes."""
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np,pandas as pd
for unit in ['s','ms','us','ns']:
    h=pd.DatetimeIndex(['2020-01-01 00:00','2020-01-01 01:00','2020-01-01 03:00'],tz='UTC').as_unit(unit)
    splits=np.flatnonzero(np.diff(h.as_unit('ns').asi8)!=3600*10**9)+1
    assert splits.tolist()==[2],(unit,splits)
print('PASS: identical contiguous-hour segmentation for second, millisecond, microsecond and nanosecond timestamps')
