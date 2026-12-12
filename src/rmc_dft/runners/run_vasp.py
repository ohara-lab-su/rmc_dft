"""RMC-DFT の VASP 実行と、次の RMC 計算への構造の受け渡し。"""

import sys
from typing import Any, Optional

from rmc_dft.config import Config
from rmc_dft.util.poscar2cfg import contcar2cfg
from vasp_util.vasp import Vasp
from vasp_util.vasp_incar import VaspIncar
from vasp_util.vasp_log import VaspLog


def postprocess_vasp(
    vasp: Vasp,
    *,
    cfg_name: str,
    log_dir: str,
    logger: Any,
    vasp_name: Optional[str] = None,
) -> bool:
    """VASP の結果を退避・保存し、次の RMC 計算の CFG を作る。

    VASP 側の後処理で入力と出力を退避し、緩和構造を保存した後、
    この段階の CONTCAR を次の RMC 用 CFG に変換する。

    Args:
        vasp: 今回の VASP を実行したインスタンス。
        cfg_name: 次回の RMC に渡す CFG の基底名。
        log_dir: 今回の VASP に割り当てた退避先。
        logger: 結果を記録するロガー。
        vasp_name: 名前付き .vasp の基底名。省略時は VASP 側の設定に従う。

    Returns:
        CFG の作成まで完了すると True、VASP の後処理が失敗すると False。

    Raises:
        RuntimeError: CONTCAR から次回の CFG を作れなかった場合。
    """
    # BACKUP(loop番号き), CONTCAR --> POSCAR, aaa.cfg, aaa.vasp
    if not vasp.postprocess(log_dir=log_dir, cfg_name=vasp_name):
        return False

    # CONTCAR -> CFG
    logger.info(f"[vasp] == contcar2cfg(cfg_name={cfg_name}.cfg)")
    if not contcar2cfg(cfg_name):
        raise RuntimeError(f"Cannot convert CONTCAR to {cfg_name}.cfg.")
    return True


def run_vasp(
    config: Config,
    *,
    vasp_log: VaspLog,
    vasp_incar: VaspIncar,
    log_dir_vasp: str,
    msg: str,
    logger: Any,
) -> None:
    """連成の VASP を一回実行し、退避後に次回の CFG を作る。

    Args:
        config: 連成の設定と実行モード。
        vasp_log: VASP の結果収集・退避を担当するインスタンス。
        vasp_incar: この回の init で設定した INCAR。
        log_dir_vasp: 呼び出し側が採番した VASP の退避先。
        msg: 退避先と同じ通し番号。実行ログに表示する。
        logger: 呼び出し側のロガー。

    Raises:
        SystemExit: VASP の実行または VASP 固有の後処理が失敗した場合。
        RuntimeError: CONTCAR から次回の CFG を作れなかった場合。
    """
    vasp = Vasp(config=config, vasp_log=vasp_log, vasp_incar=vasp_incar, logger=logger)

    # このスクリプト自体をジョブで投げる。mpi だとジョブが システムの mpi run する
    logger.info(
        f"=============== DFT(vasp) vasp_dir={log_dir_vasp}, {msg} ============"
    )

    # ret = vasp.run(mode="job", job_cmd="qsub job_hpcs2024_node2.sh")
    # ret = vasp.run(mode="test")
    # ret = vasp.run(mode="mpi")
    # ret = vasp.run(mode="local")
    if not vasp.run(mode=config.run_mode):
        logger.error("**Error**: vasp execution failed")
        sys.exit(-1)

    if not postprocess_vasp(
        vasp,
        cfg_name=config.cfg_name,
        log_dir=log_dir_vasp,
        logger=logger,
        vasp_name=config.cfg_name,
    ):
        logger.error("**Error**: vasp postprocess failed")
        sys.exit(-1)

    logger.info("END of DFT")
    logger.info("")
