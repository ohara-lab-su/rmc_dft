#!/usr/bin/env python
"""
K.NAKADA, kengo.nakada@gmail.com

番号付き init ファイルで指定した順序に従って RMC / VASP を実行するスクリプト。
実行順序は rmc_vasp_script_sequence_dat.py の manual_sequence から読み込む。
指定シーケンス終了後、通常の RMC-DFT 交互実行へ継続することもできる。
"""

from typing import Any, Dict, List, Optional, Union, Tuple, Callable, Sequence
import os
import sys
import subprocess
import runpy
import re

# ----- QnNetworkBuilder
# from rmc_dft.rmc_pot.qn import QnNetworkBuilder
# from qn.qn_network_builder import QnNetworkBuilder


# ----- vasp-util
from vasp_util import (
    Vasp,
    VaspIncar,
    VaspKpoints,
    VaspOutcar,
    VaspPotcarBuilder,
    VaspLog,
)

# ----- rmc-util
from rmc_util import (
    RmcPot,
    RmcPotLog,
    RmcPotDat,
    RmcPotFit,
    RmcPotHst,
    RmcPotPpcf,
)

# ----- rmc-DFT
from rmc_dft.config import Config
from rmc_dft.runners.run_rmc import run_rmc
from rmc_dft.runners.run_vasp import run_vasp
from rmc_dft.runners.rmc_vasp_script import (
    _run_rmc_vasp_script_loop,
    _start_rmc_vasp_script,
)
from rmc_dft.util import next_log_dir_name as next_log_dir_name

from x_logger import XLogger


def rmc_vasp_script_sequence(
    logger,
    config,
):
    """起動時に指定された順序で、番号付き init を使って計算する。

    実行順は起動時に読み、各 init は実行段階の直前に読み込む。
    指定番号が次の共有ログ番号に合わない場合は停止する。
    continue_rmc_dft が真の場合は手動シーケンス後に RMC から通常実行へ移る。
    Ctrl+C 後に restart する場合は完了済みの項目をリストから外し、
    次の通し番号に対応する init を先頭に置く。
    """
    max_rmc_dft_loop = config.max_rmc_dft_loop
    logger.info(f"max_rmc_dft_loop: {max_rmc_dft_loop}")

    #####################################################
    # 起動モード
    #   引数なし        → 通常開始
    #                     POSCAR0 を基に RMC から開始する。
    #     python -m rmc_dft.runners.rmc_vasp_script_sequence
    #   restart 指定    → restart
    #                     作業ディレクトリとログ履歴を使って再開する。
    #     python -m rmc_dft.runners.rmc_vasp_script_sequence restart
    #####################################################

    start_loop, start_mode = _start_rmc_vasp_script(logger, config)

    #####################################################
    # sys.exit()  # コメントアウトしないとプログラムを止める

    # 手動シーケンスの順序は設定ファイルで指定する。通常ループの最終段階を変更する例：
    # stop_mode = "RMC"
    # RMC で止めるか、VASP で止めるか？
    stop_mode = "VASP"

    # RMC の実行インスタンスは各 run の runner に任せる。
    # ここでは各段階の init が使う DAT オブジェクトを用意する。

    # 新規 DAT の既定は固定形式。自由形式が必要な機能は作業側の init で選ぶ。
    # 既存 DAT を開く場合は、そのファイルの形式を引き継ぐ。
    # 自由形式で高度な幾何拘束を使う例では、RMC_POT 実行バイナリの
    # _ADVANCED_GEOM_CONST が有効であることを確認する。
    # make AGC=0  # Qn / SNC を使う RMC_POT のビルド例。
    rmc_dat = RmcPotDat(
        config=config,
        logger=logger,
        use_free_format=False,
    )

    # 2. VASP 関係インスタンス
    vasp_log = VaspLog(logger=logger)
    vasp_incar = VaspIncar(config=config, logger=logger)
    vasp_kpoints = VaspKpoints(config=config, logger=logger)

    # 現行 rmc_vasp_script.py と同じ init 選択状態。
    # init ファイル自体は各 run 直前に runpy.run_path() で毎回再読込する。
    rmc_init_file = "rmc_init.py"
    rmc_vasp_init_file = "rmc_vasp_init.py"

    #####################################################
    # 手動シーケンス設定
    #
    # 実行順は rmc_vasp_script_sequence_dat.py で設定し、起動時に一度読む。
    # restart 時もリストは先頭から確認するため、次の番号から並べる。
    #####################################################
    sequence_namespace = runpy.run_path("rmc_vasp_script_sequence_dat.py")
    manual_sequence = sequence_namespace["manual_sequence"]
    continue_rmc_dft = sequence_namespace.get("continue_rmc_dft", False)

    for init_file in manual_sequence:
        rmc_match = re.fullmatch(r"rmc_init_(\d+)\.py", init_file)
        vasp_match = re.fullmatch(r"rmc_vasp_init_(\d+)\.py", init_file)

        if rmc_match:
            expected_msg = int(rmc_match.group(1))

            # RMC と VASP で共通の次番号を、リストの RMC init と照合する。
            log_dir_rmc = next_log_dir_name("rmc")
            msg_rmc = int(log_dir_rmc.split("_")[0].replace("log", ""))

            if msg_rmc != expected_msg:
                raise RuntimeError(
                    f"{init_file} と次のログ番号が一致しません: " f"{log_dir_rmc}"
                )

            if not os.path.isfile(init_file):
                raise FileNotFoundError(init_file)

            rmc_init_namespace = runpy.run_path(init_file)
            rmc_init_namespace["run_rmc_init"](
                config=config,
                rmc_dat=rmc_dat,
                logger=logger,
            )

            # continue_rmc_dft=True で通常ループへ移る場合に備え、
            # 現行 script と同じ CONTINUE_NUMBERED_INIT の状態を引き継ぐ。
            if rmc_init_namespace.get("CONTINUE_NUMBERED_INIT", False):
                rmc_init_file = init_file
            else:
                rmc_init_file = "rmc_init.py"

            # 富岳対応 (キャッシュ対策)
            subprocess.run(["sleep", "5"], check=True)
            subprocess.run(["ls", "-la", "./"], check=True)

            # ここで決めたログ名を渡し、RMC 側で同じ場所へ退避する。
            # 次回の DFT の初期構造ファイルは RMC の退避直後に作る。
            run_ok = run_rmc(
                config=config,
                rmc_dat=rmc_dat,
                msg=f"{msg_rmc}",
                logger=logger,
                log_dir_rmc=log_dir_rmc,
            )
            if not run_ok:
                raise RuntimeError(f"RMC_POT execution failed: {log_dir_rmc}")

            # 富岳対応 (キャッシュ対策)
            subprocess.run(["sleep", "5"], check=True)
            subprocess.run(["ls", "-la", "./"], check=True)

        elif vasp_match:
            expected_msg = int(vasp_match.group(1))

            # VASP も同じ通し番号で照合する。直前の段階が VASP でも規則は同じ。
            log_dir_vasp = next_log_dir_name("dft")
            msg_vasp = int(log_dir_vasp.split("_")[0].replace("log", ""))

            if msg_vasp != expected_msg:
                raise RuntimeError(
                    f"{init_file} と次のログ番号が一致しません: " f"{log_dir_vasp}"
                )

            if not os.path.isfile(init_file):
                raise FileNotFoundError(init_file)

            rmc_vasp_init_namespace = runpy.run_path(init_file)
            rmc_vasp_init_namespace["run_vasp_init"](
                config,
                vasp_incar=vasp_incar,
                vasp_kpoints=vasp_kpoints,
                logger=logger,
            )

            # continue_rmc_dft=True で通常ループへ移る場合に備え、
            # 現行 script と同じ CONTINUE_NUMBERED_INIT の状態を引き継ぐ。
            if rmc_vasp_init_namespace.get("CONTINUE_NUMBERED_INIT", False):
                rmc_vasp_init_file = init_file
            else:
                rmc_vasp_init_file = "rmc_vasp_init.py"

            # 富岳対応 (キャッシュ対策)
            subprocess.run(["sleep", "5"], check=True)
            subprocess.run(["ls", "-la", "./"], check=True)

            # 番号付き init に対応するログ名を渡し、VASP 側で退避する。
            run_vasp(
                config=config,
                vasp_log=vasp_log,
                vasp_incar=vasp_incar,
                log_dir_vasp=log_dir_vasp,
                msg=f"{msg_vasp}",
                logger=logger,
            )

            # 富岳対応 (キャッシュ対策)
            subprocess.run(["sleep", "5"], check=True)
            subprocess.run(["ls", "-la", "./"], check=True)

        else:
            raise ValueError(
                "manual_sequence には "
                "rmc_init_N.py または rmc_vasp_init_N.py "
                f"を指定してください: {init_file}"
            )

    # 手動シーケンスだけで終了する場合
    if not continue_rmc_dft:
        logger.info("[SEQUENCE] manual sequence finished")
        logger.info("[SEQUENCE] continue_rmc_dft = False: stop")
        sys.exit(0)

    # continue_rmc_dft = True の場合のみ、
    # 手動シーケンス終了後に通常の RMC-DFT を RMC から再開する
    logger.info("[SEQUENCE] continue_rmc_dft = True: continue normal RMC-DFT")
    start_mode = "RMC"

    _run_rmc_vasp_script_loop(
        logger,
        config,
        start_loop=start_loop,
        max_rmc_dft_loop=max_rmc_dft_loop,
        start_mode=start_mode,
        stop_mode=stop_mode,
        rmc_dat=rmc_dat,
        vasp_log=vasp_log,
        vasp_incar=vasp_incar,
        vasp_kpoints=vasp_kpoints,
        rmc_init_file=rmc_init_file,
        rmc_vasp_init_file=rmc_vasp_init_file,
    )


if __name__ == "__main__":
    logger_ = XLogger(
        log_level="debug",
        logger_name="rmc_vasp_script",
    )
    config_ = Config("config.yml")

    rmc_vasp_script_sequence(logger_, config_)
