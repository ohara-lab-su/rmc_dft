import importlib
import sys

from rmc_dft.util.poscar2cfg import (
    vasp2cfg,
    poscar2cfg,
    contcar2cfg,
)

from vasp_util.util.cell_geometry import (
    _lattice,
    cell_volume,
    cartesian_to_direct,
    wrap_direct,
    wrap_cartesian,
    minimum_image_vector,
    periodic_distance,
)

from vasp_util.util.copy_contcar_to_vasp import copy_contcar_to_vasp
from vasp_util.util.copy_vasp_to_poscar import copy_vasp_to_poscar
from vasp_util.util.ensure_vasp5_format import ensure_vasp5_format
from vasp_util.util.xdatcar2poscar import xdatcar2poscar
from vasp_util.util.make_potcar import VaspPotcarBuilder

# 形式をまたぐ変換は RMC-DFT、VASP 形式内の処理は VASP 側を再公開する。
for name in (
    "cell_geometry",
    "copy_contcar_to_vasp",
    "copy_vasp_to_poscar",
    "ensure_vasp5_format",
    "make_potcar",
    "xdatcar2poscar",
):
    module = importlib.import_module("vasp_util.util." + name)
    sys.modules[__name__ + "." + name] = module
    globals().setdefault(name, module)

sys.modules[__name__ + ".poscar2cfg"] = importlib.import_module("rmc_dft.util.poscar2cfg")
