#!/usr/bin/env python
"""
K.NAKADA, kengo.nakada@gmail.com
最新の ``logNN_rmc`` または ``logNN_dft`` を見て、次を決める。
"""

from rmc_dft.util.find_next_log_index import _iter_log_directories


def check_restart_rmc_vasp(
    config=None,
    rmc_log_filename=None,
    max_loop=None,
    logger=None,
):
    """作業ディレクトリの最新ログから再開段階を選ぶ。

    採番と同じ規則でログディレクトリを探す。最新が RMC なら VASP、
    最新が DFT か履歴が空なら RMC から始める。構造や入力は作業ディレクトリから使用する。

    Args:
        config: 従来の引数。現在の判定では使わない。
        rmc_log_filename: 従来の引数。現在の判定では使わない。
        max_loop: 従来の引数。現在の判定では使わない。
        logger: 見つけたログ番号と再開段階を記録するロガー。

    Returns:
        再開時に使うループ開始番号と、実行段階 RMC または VASP の組。
    """

    # ----------------------------------------------------------
    # logNN_rmc / logNN_dft から状態を判定
    # ----------------------------------------------------------

    # 見つかった中で最大の番号
    latest_index = -1

    # その番号の種類
    latest_stage = None

    for index_str, stage in _iter_log_directories():
        index = int(index_str)
        if index > latest_index:
            latest_index = index
            latest_stage = stage

    logger.info(f"[LOG] latest_index = {latest_index}")
    logger.info(f"[LOG] latest_stage = {latest_stage}")

    # ----------------------------------------------------------
    # 判定
    # ----------------------------------------------------------

    if latest_index < 0:
        start_loop = 0
        start_mode = "RMC"

    elif latest_stage == "rmc":
        start_loop = latest_index
        start_mode = "VASP"

    else:
        start_loop = latest_index + 1
        start_mode = "RMC"

    logger.info(f"[RESTART] start_loop={start_loop} start_mode={start_mode}")

    return start_loop, start_mode
