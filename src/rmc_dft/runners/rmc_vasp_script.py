#!/usr/bin/env python
"""
K.NAKADA, kengo.nakada@gmail.com

RMC と VASP を交互に実行する RMC-DFT 計算スクリプト。
各実行番号に対応する rmc_init_N.py / rmc_vasp_init_N.py があれば自動的に使用する。
通常開始および restart に対応する
"""

from typing import Any, Dict, List, Optional, Union, Tuple, Callable, Sequence
import os
import sys
import shutil
import subprocess
import runpy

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
from rmc_dft.util import next_log_dir_name as next_log_dir_name
from rmc_dft.util import check_restart_rmc_vasp as check_restart_rmc_vasp
from rmc_dft.config import Config
from rmc_dft.runners.run_rmc import postprocess_rmc, run_rmc
from rmc_dft.runners.run_vasp import postprocess_vasp, run_vasp
from rmc_dft.util.poscar2cfg import poscar2cfg

from x_logger import XLogger


def rmc_vasp_script(
    logger,
    config,
):
    """RMC と VASP を交互に実行し、段階ごとに共通の通し番号を割り当てる。

    restart 起動時は最新のログ名を使って開始段階を決める。
    対応する番号付き init を優先し、選んだ init を各段階の直前に再読込する。
    同じ通し番号を、init の選択と計算側に渡す退避先の両方に使う。
    RMC を Ctrl+C で中断すると、本体の停止と退避の後に次回の POSCAR を作る。
    restart は作業側の構造を使い、ログからファイルを復元しない。
    """
    max_rmc_dft_loop = config.max_rmc_dft_loop
    logger.info(f"max_rmc_dft_loop: {max_rmc_dft_loop}")

    #####################################################
    # 起動モード
    #   引数なし        → 通常開始
    #                     POSCAR0 を基に RMC から開始する。
    #     python -m rmc_dft.runners.rmc_vasp_script
    #   restart 指定    → restart
    #                     作業ディレクトリとログ履歴を使って再開する。
    #     python -m rmc_dft.runners.rmc_vasp_script restart
    #####################################################

    start_loop, start_mode = _start_rmc_vasp_script(logger, config)

    #####################################################
    # sys.exit()  # コメントアウトしないとプログラムを止める

    # 通常開始の最終ループを RMC で止める場合は、次の設定に切り替える。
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

    rmc_init_file = "rmc_init.py"
    rmc_vasp_init_file = "rmc_vasp_init.py"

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


def _start_rmc_vasp_script(logger, config):
    """初期構造を作るか、最新ログから再開段階を選ぶ。"""
    if len(sys.argv) >= 2 and sys.argv[1] == "restart":
        # ---------------------------
        # 最新の logN_rmc に続ける場合は VASP、logN_dft に続ける場合は RMC。
        #   (RMC からスタートするときは aaa.cfg がある前提)
        # VASP からなら作業側の POSCAR、RMC からなら現在の CFG が必要。
        # 保存したログから構造ファイルを復元する処理はここでは行わない。
        logger.info("[MODE] restart")
        start_loop, start_mode = check_restart_rmc_vasp(logger=logger)

    else:
        # ---------------------------
        # POSCAR0 から初期構造を作る。通常開始でも採番は既存の履歴に続ける。
        logger.info("[MODE] normal start")

        shutil.copy(f"POSCAR0", "POSCAR")
        # 初期CFG 作成 (POSCAR to CFG)
        if not poscar2cfg(cfg_name=config.cfg_name):
            raise RuntimeError(f"Cannot create {config.cfg_name}.cfg from POSCAR.")
        start_loop = 0
        start_mode = "RMC"

    return start_loop, start_mode


def _run_rmc_vasp_script_loop(
    logger,
    config,
    *,
    start_loop,
    max_rmc_dft_loop,
    start_mode,
    stop_mode,
    rmc_dat,
    vasp_log,
    vasp_incar,
    vasp_kpoints,
    rmc_init_file,
    rmc_vasp_init_file,
):
    """番号付き init を使う通常ループ。手動シーケンスからの継続にも使う。"""

    def run_rmc_step(log_dir_rmc, _loop_index):
        nonlocal rmc_init_file

        # 連成の通し番号を決める。log008_rmc なら msg は 8。
        # 同じ番号を init の選択とこの run のログ退避先に使う。
        msg_rmc = int(log_dir_rmc.split("_")[0].replace("log", ""))

        # ----------------------------------------------------------------
        # RMC のパラメーターを作る。rmc_init_8.py のように通し番号で指定する。
        # 現在 run の番号付き init があれば使用する。
        # 無ければ、現在選択中の init を毎回ファイルから再読込する。
        # 対象 run の読込前なら、実行中に後続の init を追加・編集できる。
        # 番号付き init の設定例（その init のファイルに記述）：
        # CONTINUE_NUMBERED_INIT = True  # 後続の同種の run でも再読込する。
        # CONTINUE_NUMBERED_INIT = False  # この run の後は通常の init に戻す。
        numbered_rmc_init_file = f"rmc_init_{msg_rmc}.py"
        if os.path.isfile(numbered_rmc_init_file):
            rmc_init_file = numbered_rmc_init_file

        if os.path.isfile(rmc_init_file):
            rmc_init_namespace = runpy.run_path(rmc_init_file)
            rmc_init_namespace["run_rmc_init"](
                config=config,
                rmc_dat=rmc_dat,
                logger=logger,
            )

            if rmc_init_file != "rmc_init.py":
                if not rmc_init_namespace.get("CONTINUE_NUMBERED_INIT", False):
                    rmc_init_file = "rmc_init.py"
        # ----------------------------------------------------------------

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

    def before_vasp_step():
        # 富岳対応 (キャッシュ対策)
        subprocess.run(["sleep", "5"], check=True)
        subprocess.run(["ls", "-la", "./"], check=True)

    def run_vasp_step(log_dir_vasp, _loop_index):
        nonlocal rmc_vasp_init_file

        # RMC の退避後に VASP の次番号を採る。log009_dft なら msg は 9。
        # RMC と VASP の履歴を通しで数え、各段階で番号を1つ進める。
        msg_vasp = int(log_dir_vasp.split("_")[0].replace("log", ""))

        # ----------------------------------------------------------------
        # VASP のパラメーターを作る。rmc_vasp_init_9.py のように通し番号で指定する。
        # 現在 run の番号付き init があれば使用する。
        # 無ければ、現在選択中の init を毎回ファイルから再読込する。
        # 対象 run の読込前なら、実行中に後続の init を追加・編集できる。
        # 番号付き init の設定例（その init のファイルに記述）：
        # CONTINUE_NUMBERED_INIT = True  # 後続の同種の run でも再読込する。
        # CONTINUE_NUMBERED_INIT = False  # この run の後は通常の init に戻す。
        numbered_vasp_init_file = f"rmc_vasp_init_{msg_vasp}.py"
        if os.path.isfile(numbered_vasp_init_file):
            rmc_vasp_init_file = numbered_vasp_init_file

        if os.path.isfile(rmc_vasp_init_file):
            rmc_vasp_init_namespace = runpy.run_path(rmc_vasp_init_file)
            rmc_vasp_init_namespace["run_vasp_init"](
                config,
                vasp_incar=vasp_incar,
                vasp_kpoints=vasp_kpoints,
                logger=logger,
            )

            if rmc_vasp_init_file != "rmc_vasp_init.py":
                if not rmc_vasp_init_namespace.get(
                    "CONTINUE_NUMBERED_INIT",
                    False,
                ):
                    rmc_vasp_init_file = "rmc_vasp_init.py"
        # ----------------------------------------------------------------

        # 番号付き init に対応するログ名を渡し、VASP 側で退避する。
        run_vasp(
            config=config,
            vasp_log=vasp_log,
            vasp_incar=vasp_incar,
            log_dir_vasp=log_dir_vasp,
            msg=f"{msg_vasp}",
            logger=logger,
        )

        # ----- make aaa.top -----------------
        # from qn_util.qn_network_builder import QnNetworkBuilder
        # builder = QnNetworkBuilder.from_poscar(
        #     poscar_name=f"{config.cfg_name}.vasp",
        #     # config_name=f"{config.cfg_name}.json",
        #     config_name=f"qn_config.json",
        # )
        # builder.write_all(f"{config.cfg_name}")
        # shutil.copyfile(f"{config.cfg_name}_rmc_fnc3.fnc", f"{config.cfg_name}.fnc")
        # shutil.copyfile(f"{config.cfg_name}_rmc_unit.top", f"{config.cfg_name}.top")
        # ------------------------------------

        # 富岳対応 (キャッシュ対策)
        subprocess.run(["sleep", "5"], check=True)
        subprocess.run(["ls", "-la", "./"], check=True)

    _run_rmc_vasp_loop(
        start_loop,
        max_rmc_dft_loop,
        start_mode,
        stop_mode,
        run_rmc_step,
        run_vasp_step,
        before_vasp_step=before_vasp_step,
        logger=logger,
    )


def _run_rmc_vasp_loop(
    start_loop,
    loop_count,
    start_mode,
    stop_mode,
    run_rmc_step,
    run_vasp_step,
    *,
    before_vasp_step=None,
    logger=None,
):
    """交互の実行順と共通採番を管理し、各段階を一回ずつ呼ぶ。"""
    last_loop = start_loop + loop_count - 1
    for i in range(start_loop, start_loop + loop_count):
        # ------------------- RMC ------------------------
        if start_mode == "RMC":
            run_rmc_step(next_log_dir_name("rmc"), i)

            # STOP mode が RMC のときに RMC で止める
            if i == last_loop and stop_mode == "RMC":
                break
            start_mode = "VASP"

        if logger is not None:
            logger.info("")
            logger.info("=====================")
            logger.info("=====================")
            logger.info("")

        # ------------------- DFT ------------------------
        if start_mode == "VASP":
            # RMC の結果退避が済んでから次の DFT 番号を決める。
            if before_vasp_step is not None:
                before_vasp_step()
            run_vasp_step(next_log_dir_name("dft"), i)

            # STOP mode が VASP のときに VASP で止める
            if i == last_loop and stop_mode == "VASP":
                break
            start_mode = "RMC"


def _run_rmc_vasp_prepared(
    rmc,
    vasp,
    *,
    cfg_name,
    element_info,
    mode,
    max_rmc_dft_loop,
    logger,
):
    """旧クラス API 用に、設定済みの構造と計算条件で交互実行する。"""

    def run_rmc_step(log_rmc_dir, i):
        logger.info(f"== RmcPot{str(i)}, log_dir={log_rmc_dir}")
        # rmc.run(cfg_name=cfg_name)
        try:
            run_ok = rmc.run()
        except KeyboardInterrupt:
            postprocess_rmc(
                rmc,
                cfg_name=cfg_name,
                log_dir=log_rmc_dir,
                logger=logger,
                element_info=element_info,
                interrupted=True,
            )
            raise
        postprocess_rmc(
            rmc,
            cfg_name=cfg_name,
            log_dir=log_rmc_dir,  # loop での名前変更に対応
            logger=logger,
            element_info=element_info,  # element_info="label.txt"
        )
        if not run_ok:
            raise RuntimeError("RMC_POT execution failed.")

    def run_vasp_step(log_dft_dir, i):
        logger.info(
            f"== Vasp{str(i)}, mode={mode}, log_dir={log_dft_dir}"
        )
        if not vasp.run(mode=mode):
            raise RuntimeError("VASP execution failed.")
        if not postprocess_vasp(
            vasp,
            cfg_name=cfg_name,
            log_dir=log_dft_dir,  # loop での名前変更に対応
            logger=logger,
            vasp_name=cfg_name,
        ):
            raise RuntimeError("VASP postprocessing failed.")
        logger.info("loop end " + str(i))

    _run_rmc_vasp_loop(
        0,
        max_rmc_dft_loop,
        "RMC",
        "VASP",
        run_rmc_step,
        run_vasp_step,
    )
    logger.info("run end")


if __name__ == "__main__":
    logger_ = XLogger(
        log_level="debug",
        logger_name="rmc_vasp_script",
    )

    config_ = Config("config.yml")
    rmc_vasp_script(
        logger=logger_,
        config=config_,
    )
