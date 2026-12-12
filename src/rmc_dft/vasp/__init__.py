"""
K.NAKADA, kengo.nakada@gmail.com
"""

import importlib
import sys

from vasp_util.vasp import Vasp
from vasp_util.vasp_incar import VaspIncar
from vasp_util.vasp_kpoints import VaspKpoints
from vasp_util.vasp_potcar import VaspPotcarBuilder
from vasp_util.vasp_log import VaspLog
from vasp_util.vasp_outcar import VaspOutcar

from vasp_util.vasp_poscar import VaspPoscar
from vasp_util.vasp_poscar_analyzer import VaspPoscarAnalyzer

# 旧 rmc_dft.vasp.<module> は VASP の実装元を再公開する。
for name in (
    "vasp",
    "vasp_incar",
    "vasp_kpoints",
    "vasp_log",
    "vasp_outcar",
    "vasp_poscar",
    "vasp_poscar_analyzer",
    "vasp_potcar",
):
    module = importlib.import_module("vasp_util." + name)
    sys.modules[__name__ + "." + name] = module
    globals()[name] = module
