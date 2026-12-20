"""Measure and record the numerical thread limit in the timing process."""
import ctypes
import platform
import sys
import numpy as np
from .scan import check


def check_pools(pools):
    check(pools and all(p["threads"]==1 for p in pools),"unexpected numerical thread count")
    return pools


def runtime():
    info=np.__config__.CONFIG.get("Build Dependencies",{}).get("blas",{})
    if sys.platform=="darwin" and info.get("name")=="accelerate":
        lib=ctypes.CDLL("/System/Library/Frameworks/Accelerate.framework/Accelerate")
        lib.BLASSetThreading.argtypes=[ctypes.c_uint]
        lib.BLASSetThreading.restype=ctypes.c_int
        lib.BLASGetThreading.argtypes=[]
        lib.BLASGetThreading.restype=ctypes.c_uint
        check(lib.BLASSetThreading(1)==0 and lib.BLASGetThreading()==1,"BLAS threading")
        pools=[dict(library="Accelerate",api="BLASGetThreading",threads=1)]
    else:
        from threadpoolctl import threadpool_info
        pools=[dict(library=p["internal_api"],api="threadpoolctl",threads=p["num_threads"])
               for p in threadpool_info()]
    return dict(pools=check_pools(pools),python=platform.python_version(),
                os=platform.system(),release=platform.release(),arch=platform.machine(),
                numpy=np.__version__)
