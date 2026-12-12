#!/usr/bin/env python
# K.NAKADA, kengo.nakada@gmail.com
#
# convert from VASP POSCAR file to RMC_POT cfg file
# python3 ./Rvasp2cfg_nonLIB2025.py input_file_name_without_extention
################################################################################
# 2025.06.19
# vasp -> cfg
#
# 2018.08.17
#  Python2/3 両対応
#
# 2014.10.08
#    Rvasp2cfg.py に仕様を合わせる
#    --> オプション関係を追加
#
# 2014.10.01
#    1st version
#
################################################################################
"""POSCAR 形式の構造を読み、RMC_POT の CFG に変換する。"""

import logging
import os
import sys
from typing import Any, Optional

# from numpy import *
import numpy as np
from vasp_util.vasp_poscar import VaspPoscar


def contcar2cfg(
    cfg_name: str,
    logger: Optional[Any] = None,
):
    """作業ディレクトリの CONTCAR から RMC_POT の CFG を作る。

    2025.10.29 に CONTCAR に対応し、POSCAR 形式の読み込みと CFG 出力を共通化した。

    Args:
        cfg_name: 出力ファイル <cfg_name>.cfg の基底名。
        logger: 入出力ファイル名を記録するロガー。省略時は標準ロガーを使う。

    Returns:
        CFG の書き出しに成功すると True、入力が見つからないか読み込めない場合は False。

    Raises:
        ValueError: 入力の格子、倍率、座標または原子数の記述が不正な場合。
        OSError: 出力 CFG を開くか書くことができない場合。
    """
    return poscar2cfg(cfg_name=cfg_name, poscar_name="CONTCAR", logger=logger)


def poscar2cfg(
    cfg_name: str,
    poscar_name: Optional[str] = None,
    logger: Optional[Any] = None,
) -> bool:
    """POSCAR 形式のファイルから RMC_POT の CFG を作る。

    VaspPoscar が入力を一度読み、Cartesian の場合は倍率を適用して
    既存の変換メソッドで分率座標に揃える。この関数で格子を半分にし、
    座標を 2*x - 1 でセル中心基準へ換算して、元の型順で原子系 CFG に書く。

    Args:
        cfg_name: 出力ファイル <cfg_name>.cfg の基底名。
        poscar_name: 入力ファイル名。省略すると作業ディレクトリの POSCAR。
        logger: 入出力ファイル名を記録するロガー。省略時は標準ロガーを使う。

    Returns:
        CFG の書き出しに成功すると True、入力が見つからないか読み込めない場合は False。

    Raises:
        ValueError: 入力の格子、倍率、座標または原子数の記述が不正な場合。
        OSError: 出力 CFG を開くか書くことができない場合。
    """
    if logger is None:
        # logger = XLogger(logger_name="contcar2cfg")
        logger = logging.getLogger("contcar2cfg")

    if poscar_name is None:
        poscar_name = "POSCAR"

    logger.info(f"== poscar2cfg(poscar_name={poscar_name}, cfg_name={cfg_name})")
    logger.info(f"INPUT file name : {poscar_name}")
    logger.info(f"OUTPUT file name: {cfg_name}.cfg")

    if not os.path.exists(poscar_name):
        logger.error(f"{poscar_name} file not found")
        return False
    # def readcfg():
    ###############################################
    # comment
    # ntype
    # type_
    # natom
    # t1_x,t1_y,t1_z
    # t2_x,t2_y,t2_z
    # t3_x,t3_y,t3_z
    # position

    ###############################################
    ## Open vasp file
    ##
    # tmp = open(cfg_name + ".vasp")
    # POSCAR / CONTCAR / .vasp は指定された名前のまま同じ読取処理に渡す。
    try:
        poscar = VaspPoscar(poscar_name)
    except (OSError, UnicodeError):
        logger.error(f"Error: {poscar_name} file open failed")
        return False
    ###############################################
    ## Read Header
    ##
    # 原子数と型番号は元の POSCAR の元素ブロック順に従う。
    # t = datlines[7].split()
    # natom = t[0]
    type_ = poscar.get_elements_index()
    natom = sum(type_)
    # t = datlines[8].split()
    # ntype = t[0]
    ntype = len(type_)

    ## We don't construct fixed molecule.
    # nmoles = datlines[9]
    # angles = datlines[10]

    ###############################################
    ## Read Lattice Vector
    ##
    # 倍率適用済みの全格子ベクトル。CFG の半格子化は DATA convert で行う。
    lattice = poscar.get_lattice_vectors()
    (t1_x, t1_y, t1_z), (t2_x, t2_y, t2_z), (t3_x, t3_y, t3_z) = lattice

    ###############################################
    ## Read Atoms
    ##
    # 旧版に残っていた CFG 側の型ブロック読取例。入力 POSCAR の型は上で取得済み。
    # _lines = 17
    # type_ = np.zeros((int(ntype) + 1))
    # for i in range(int(ntype)):
    #    _lines += 1
    #    n = datlines[_lines].split()
    #    type_[i] = n[0]
    #    _lines += 1
    #    tmp = datlines[_lines]
    #    _lines += 1
    #    tmp = datlines[_lines]
    #    _lines += 1
    #    tmp = datlines[_lines]

    ###############################################
    ## Read Internal Coordinate
    ##
    # VaspPoscar で Direct／Cartesian の両方を分率座標に揃えている。
    fractional = poscar.get_coords_direct()
    if len(fractional) != natom:
        raise ValueError("CFG の型別原子数の合計と分率座標の行数が一致しません。")
    position = np.zeros((int(natom) + 1, 3))  # final row is dummy
    position[:natom] = fractional
    # print position[i,0], position[i,1], position[i,2]

    ###############################################
    ## DATA convert
    ##
    t1_x = t1_x * 0.5
    t1_y = t1_y * 0.5
    t1_z = t1_z * 0.5

    t2_x = t2_x * 0.5
    t2_y = t2_y * 0.5
    t2_z = t2_z * 0.5

    t3_x = t3_x * 0.5
    t3_y = t3_y * 0.5
    t3_z = t3_z * 0.5

    for i in range(int(natom)):
        position[i, 0] = position[i, 0] * 2 - 1
        position[i, 1] = position[i, 1] * 2 - 1
        position[i, 2] = position[i, 2] * 2 - 1

    ###############################################
    ## OUTPUT for cfg
    cfg = open(cfg_name + ".cfg", "w")

    print(
        " (Version 3 format configuration file) !file created by SimpleCfg::save !",
        file=cfg,
    )
    print("comment", file=cfg)
    print("", file=cfg)
    print("", file=cfg)
    print(
        "                0               0               0 moves generated, tried, accepted",
        file=cfg,
    )
    print("          0              configurations saved", file=cfg)
    print("", file=cfg)
    print("      %d molecules of all types" % natom, file=cfg)
    print("          %d types of molecules " % ntype, file=cfg)
    print("          1 is the largest number of atoms in a molecule ", file=cfg)
    print("          0 Euler angles are provided ", file=cfg)
    print(" ", file=cfg)
    print("          F (box is cubic)	", file=cfg)
    print("            Defining vectors are: ", file=cfg)
    print("             %13.9f %13.9f %13.9f" % (t1_x, t1_y, t1_z), file=cfg)
    print("             %13.9f %13.9f %13.9f" % (t2_x, t2_y, t2_z), file=cfg)
    print("             %13.9f %13.9f %13.9f" % (t3_x, t3_y, t3_z), file=cfg)
    print("", file=cfg)

    for i in range(ntype):
        print("       %d molecules of type  %d" % (type_[i], (i + 1)), file=cfg)
        print("          1 atomic sites ", file=cfg)
        print("              0.000000   0.000000   0.000000", file=cfg)
        print("", file=cfg)

    for i in range(int(natom)):
        print(
            " %13.9f %13.9f %13.9f" % (position[i, 0], position[i, 1], position[i, 2]),
            file=cfg,
        )

    cfg.close()
    return True


def vasp2cfg(
    vasp_name: str,
    cfg_name: str = None,
    logger: Optional[Any] = None,
):
    """名前付きの .vasp ファイルから RMC_POT の CFG を作る。

    poscar2cfg と異なり、入力は .vasp を付ける前の基底名で指定する。

    Args:
        vasp_name: 入力 <vasp_name>.vasp の基底名。
        cfg_name: 出力 CFG の基底名。省略すると vasp_name。
        logger: 入出力ファイル名を記録するロガー。省略時は標準ロガーを使う。

    Returns:
        CFG の書き出しに成功すると True、入力が見つからないか読み込めない場合は False。

    Raises:
        ValueError: 入力の格子、倍率、座標または原子数の記述が不正な場合。
        OSError: 出力 CFG を開くか書くことができない場合。
    """
    if cfg_name is None:
        cfg_name = vasp_name

    return poscar2cfg(cfg_name=cfg_name, poscar_name=f"{vasp_name}.vasp", logger=logger)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    logger_ = logging.getLogger("cfg2poscar")
    # logger_ = XLogger(log_level="info", logger_name="vasp2cfg")

    if len(sys.argv) < 2:
        logger_.error("Usage: python Rvasp2cfg_nonLIB2025.py vasp_name [cfg_name]")
        sys.exit(1)

    vasp_name_: str = sys.argv[1]

    if len(sys.argv) >= 3:
        cfg_name_: str = sys.argv[2]
    else:
        cfg_name_: str = vasp_name_

    logger_.info(f"vasp_name = {vasp_name_}")
    logger_.info(f"cfg_name  = {cfg_name_}")

    ret = vasp2cfg(
        vasp_name=vasp_name_,
        cfg_name=cfg_name_,
        logger=logger_,
    )

    if not ret:
        logger_.error("vasp2cfg failed")
        sys.exit(1)
