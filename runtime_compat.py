"""Process-local workaround for broken Windows WMI and bounded BLAS threads."""
import os,platform
os.environ['OMP_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
def unavailable_wmi(*args,**kwargs):
    raise OSError('WMI disabled only in this research process')
platform._wmi_query=unavailable_wmi
