# from rmc_dft.rmc_pot.util.cfg2poscar import cfg2poscar
import importlib
import sys

from rmc_util.util.cfg2poscar import cfg2poscar

modules = [
    "cfg2poscar",
    "gromacs_top_to_rmc_top",
    "zeolite",
]

# 旧サブモジュール名を残し、関数 cfg2poscar の再公開も保つ。
for name in modules:
    module = importlib.import_module("rmc_util.util." + name)
    sys.modules[__name__ + "." + name] = module
    globals().setdefault(name, module)
