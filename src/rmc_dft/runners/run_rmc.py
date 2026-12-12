"""RMC-DFT の RMC 実行と、次の VASP 計算への構造の受け渡し。"""

import os
import shutil
from typing import Any, Optional, Sequence, Union

from rmc_dft.config import Config
from rmc_util.util.cfg2poscar import cfg2poscar
from rmc_util.rmc_pot import RmcPot
from rmc_util.rmc_pot_dat import RmcPotDat
from rmc_util.rmc_pot_hst import RmcPotHst
from rmc_util.rmc_pot_log import RmcPotLog


def postprocess_rmc(
    rmc: RmcPot,
    *,
    cfg_name: str,
    log_dir: str,
    logger: Any,
    element_info: Optional[Union[str, Sequence[str]]] = None,
    interrupted: bool = False,
) -> None:
    """RMC の結果を退避してから、次の VASP 計算の POSCAR を作る。

    中断時は本体の停止を待って退避する。今回の退避先に CFG がある場合は
    作業ディレクトリの CFG から POSCAR を作り、変換失敗を警告に残す。

    Args:
        rmc: 今回の RMC を実行した RmcPot。
        cfg_name: 入力 CFG と RMC 出力の基底名。
        log_dir: 今回の RMC に割り当てた退避先。
        element_info: CFG の型順に対応する元素情報。
        logger: 結果と失敗理由を記録するロガー。
        interrupted: Ctrl+C による中断後の処理なら True。
    """
    # 1) DATA-collect、2) BACKUP
    rmc.postprocess(log_dir=log_dir, cfg_name=cfg_name)

    # 3) xxx.CFG --> POSCAR (VASP4) 変換(xxx.vasp) --> VASP5 変換(xxx.vasp)
    # 他のコードを使っても基本は poscar 経由を念頭におく。
    # RMC_POT 結果から、POSCAR (VASP4 style) 作成
    # --> xxx.vasp
    # 元の入力 POSCAR と干渉するため、変換時は名前付き .vasp に書く。
    # 作業用 POSCAR へのコピーは RMC 結果の退避後に runner が行う。
    # CFG に元素情報がないため、必要に応じて型順の元素情報を指定する。
    # element_info = "label.txt"
    logger.info(f"[rmc_pot] element_info = {element_info}")
    logger.info(f"[rmc_pot] == cfg2poscar({cfg_name}.vasp)")

    ###########################
    # cfg2poscar update のため廃止
    # # VASP4 --> VASP5
    # self._logger.info(f"== ensure vasp5 format ({cfg_name}.vasp)")
    # self.ensure_vasp5_format(
    #     poscar_name=f"{cfg_name}.vasp",
    #     element_info=element_info,
    # )
    # 現在は cfg2poscar に元素情報を渡す。別途 ensure_vasp5_format() は呼ばない。
    ###########################

    # 今回の CFG を退避したあと、作業用 POSCAR を次回の DFT 入力に置き換える。
    if interrupted:
        cfg_filename = os.path.basename(f"{cfg_name}.cfg")
        if not os.path.isfile(os.path.join(log_dir, cfg_filename)):
            return

    try:
        if not cfg2poscar(cfg_name, element_info=element_info, logger=logger):
            raise RuntimeError(f"Cannot convert {cfg_name}.cfg to VASP format.")

        # xxx.vasp を POSCAR 名でもコピー
        shutil.copy(f"{cfg_name}.vasp", "POSCAR")
    except (Exception, SystemExit) as error:
        if not interrupted:
            raise
        logger.warning(f"Could not update POSCAR after RMC interruption: {error}")


def run_rmc(
    config: Config,
    *,
    rmc_dat: RmcPotDat,
    log_dir_rmc: str,
    msg: str,
    logger: Any,
) -> bool:
    """連成の RMC を一回実行し、退避後に次回の POSCAR を作る。

    Args:
        config: 連成の設定。
        rmc_dat: この回の init で設定した DAT。
        log_dir_rmc: 呼び出し側が採番した RMC の退避先。
        msg: 退避先と同じ通し番号。実行ログに表示する。
        logger: 呼び出し側のロガー。

    Returns:
        入力検査と RMC 実行に成功し、後処理と集計を終えた場合は True。
        入力検査または RMC 実行が失敗した場合は False。
    """
    rmc_log = RmcPotLog(cfg_name=config.cfg_name, logger=logger)
    rmc = RmcPot(
        rmc_dat=rmc_dat,
        rmc_log=rmc_log,
        config=config,
        logger=logger,
    )

    # aaa.cfg がすでにある前提
    logger.info(f"[rmc] =============== RMC(RMC_POT) {msg} ============")
    logger.info(f"[rmc] rmc_dir = {log_dir_rmc}")

    if not rmc.preprocess():
        logger.error("**Error**: RMC_POT input validation failed.")
        return False

    # cutoff と FNC の矛盾チェック
    if not rmc.check_fnc_cutoff_consistency(cfg_name=config.cfg_name):
        logger.error("**Error**: FNC and cutoff are inconsistent.")
        return False

    # RMC_POT の終了方法に関係なく後処理を行う。
    # 分離前の example と同じく、HST 読み込みより先に退避と変換を行う。
    interrupted = False
    try:
        run_ok = rmc.run()
    except KeyboardInterrupt:
        interrupted = True
        raise
    finally:
        postprocess_rmc(
            rmc,
            cfg_name=config.cfg_name,
            log_dir=log_dir_rmc,
            logger=logger,
            element_info=config.element_info,
            interrupted=interrupted,
        )

    if not run_ok:
        logger.error("**Error**: RMC_POT execution failed.")
        return False

    # インスタンス生成時にログ読み込みする
    hst = RmcPotHst(cfg_name=config.cfg_name)  # sample.cfg → sample.hst
    logger.info("[rmc] end")

    # 連成では自動収束ループを使わないため、旧例と同じく loop = 0。
    loop = 0
    generated = hst.get_generated(loop)
    chi2_tot = hst.get_chi2_tot(loop)
    chi2_set1 = hst.get_chi2_set1(loop)
    acc = hst.get_accepted_per_tried(loop)

    logger.info(f"[rmc] ====================")
    logger.info(f"[rmc] RMC is converged.")
    logger.info(f"[rmc]   loop index           = {loop}")
    logger.info(f"[rmc]   generated            = {generated}")
    logger.info(f"[rmc]   chi2_tot             = {chi2_tot:.6e}")
    logger.info(f"[rmc]   chi2/F(Q)_set#1      = {chi2_set1:.6e}")
    logger.info(f"[rmc]   accepted/tried       = {acc:.6e}")

    logger.info(f"[rmc] END of RMC")
    logger.info(f"")
    return True
