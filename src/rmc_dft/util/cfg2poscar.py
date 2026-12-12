"""CFG→VASP の旧 import パス。変換の実装は rmc_util にある。"""

from rmc_util.util.cfg2poscar import (
    cfg2poscar as cfg2poscar,
    make_vasp_elements_line as make_vasp_elements_line,
    parse_elements as parse_elements,
)


if __name__ == "__main__":
    from rmc_util.util.cfg2poscar import _main

    _main()
