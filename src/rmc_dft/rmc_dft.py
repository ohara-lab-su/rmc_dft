#!/usr/bin/env python
"""
K.NAKADA, kengo.nakada@gmail.com
"""

from typing import Optional, Sequence, Union

# ------- RMC-DFT
from rmc_dft.config import Config
from rmc_dft.runners.rmc_vasp_script import _run_rmc_vasp_prepared, rmc_vasp_script
from rmc_dft.runners.run_vasp import postprocess_vasp
from rmc_dft.util.poscar2cfg import contcar2cfg, poscar2cfg, vasp2cfg

# ------- RMC
from rmc_util.rmc_pot import RmcPot
from rmc_util.rmc_pot_log import RmcPotLog

# ----- DFT
from vasp_util.vasp import Vasp
from vasp_util.vasp_log import VaspLog

from x_logger import XLogger


class RmcDft:
    """RmcPot と Vasp を使い、CFG と POSCAR を受け渡して交互に実行する。"""

    def __init__(
        self,
        rmc_code: Optional[str] = None,  # "RmcPot"
        dft_code: Optional[str] = None,  # "Vasp",
        max_rmc_dft_loop: Optional[int] = None,
        config: Optional[Config] = None,
        logger: Optional[XLogger] = None,
        *,
        cfg_name: Optional[str] = None,
    ):
        """
        RMCとDFTの統合実行クラス。

        Args:
            rmc_code (str): RMCコード名 ("RmcPot", "RmcProfile" など)
            dft_code (str): DFTコード名 ("Vasp", "QE" など)
            max_rmc_dft_loop (int): RMC-DFTループの最大回数
            config (Config): 設定オブジェクト
            logger (XLogger): ロガー（指定がなければ新規作成）
            cfg_name (str): CFGファイルのベース名
        """
        logger = logger or XLogger()
        config = config or Config()

        if rmc_code is None:
            rmc_code = config.rmc_code
        if dft_code is None:
            dft_code = config.dft_code
        if cfg_name is None:
            cfg_name = config.cfg_name
        if max_rmc_dft_loop is None:
            max_rmc_dft_loop = config.max_rmc_dft_loop

        if rmc_code is None or dft_code is None or cfg_name is None:
            raise ValueError("rmc_code, dft_code, cfg_name must not be None")

        self._logger = logger
        self._cfg_name = cfg_name
        self._config = config
        self._max_rmc_dft_loop = max_rmc_dft_loop
        self._dft_code = dft_code
        self._rmc_code = rmc_code

        # --- RMC部分の動的生成 ---
        rmc_log_class = globals().get(f"{rmc_code}Log")
        rmc_class = globals().get(rmc_code)

        if rmc_log_class is None or rmc_class is None:
            raise ValueError(f"Unknown RMC code: {rmc_code}")

        # self._rmc_log = rmc_log_class(
        #     config=self._config,
        #     _logger=_logger,
        # )
        self._rmc = rmc_class(
            config=self._config,
            logger=logger,
        )

        # --- DFT部分の動的生成 ---
        dft_log_class = globals().get(f"{dft_code}Log")
        dft_class = globals().get(dft_code)

        if dft_log_class is None or dft_class is None:
            raise ValueError(f"Unknown DFT code: {dft_code}")

        # self._dft_log = dft_log_class(
        #     self._config,
        #     _logger=_logger,
        # )
        self._dft = dft_class(
            config=config,
            logger=logger,
        )

    def set_cfg_name(self, cfg_name: str):
        """連成クラスとその設定で用いる CFG の基底名を更新する。

        Args:
            cfg_name: 新しい CFG の基底名。
        """
        self._cfg_name: str = cfg_name
        self._config.cfg_name = cfg_name

    def set_max_rmc_dft_loop(self, max_rmc_dft_loop: int):
        """交互実行の最大ループ回数をクラスと設定に反映する。

        Args:
            max_rmc_dft_loop: RMC と VASP を実行する最大ループ回数。
        """
        self._max_rmc_dft_loop: int = max_rmc_dft_loop
        self._config.max_rmc_dft_loop = max_rmc_dft_loop

    def init(self, cfg_name: str):
        # self._dft.init(cfg_name)
        # self._rmc.init(cfg_name)
        """従来の呼び出し用に初期化の入口を保持する。

        現在は入力生成を行わない。各計算の設定は呼び出し側の init で行う。

        Args:
            cfg_name: 従来の引数。現在の処理では使わない。
        """
        pass

    def preprocess(self):
        # self._dft.preprocess(cfg_name)
        """Vasp.preprocess() に VASP の入力ファイル検査を委譲する。

        Raises:
            SystemExit: VASP に必要な入力ファイルがない場合。
        """
        self._dft.preprocess()

    def postprocess(self):
        # self._dft.postprocess(cfg_name)
        """VASP の結果を退避して、次の RMC 用 CFG を作る。

        設定の dft_log_dir に退避し、緩和構造の保存に成功してから CONTCAR を CFG に変換する。

        Raises:
            RuntimeError: VASP の後処理または CFG 変換が失敗した場合。
        """
        if not postprocess_vasp(
            self._dft,
            cfg_name=self._cfg_name,
            log_dir=self._config.dft_log_dir,
            logger=self._logger,
        ):
            raise RuntimeError("VASP postprocessing failed.")

    def run(
        self,
        mode: Optional[str] = "local",
        max_rmc_dft_loop: Optional[int] = None,
        *,
        logger: Optional[XLogger] = XLogger(),
    ):
        """RMC と VASP を指定回数まで交互に実行する。

        設定済みの入力を使う従来の入口。交互実行と通し番号は runner が管理する。
        番号付き init と再開には通常・手動の起動スクリプトを使う。
        RMC の CFG を VASP の POSCAR に、VASP の CONTCAR を次回の RMC の CFG に渡す。

        Args:
            mode: Vasp.run() に渡す実行モード。既定値は local。
            max_rmc_dft_loop: 実行する最大回数。省略するとインスタンス側の設定を使う。
            logger: 従来の引数。実行ログはインスタンスのロガーへ出す。

        Raises:
            ValueError: 最大ループ回数が設定されていない場合。
            RuntimeError: 計算、VASP の後処理、または構造変換が失敗した場合。
            KeyboardInterrupt: 計算が Ctrl+C で中断された場合。
        """
        self._logger.info(f"== run({mode})")

        if max_rmc_dft_loop is None:
            max_rmc_dft_loop = self._max_rmc_dft_loop

        if max_rmc_dft_loop is None:
            raise ValueError("max_rmc_dft_loop is not set")

        self._config.max_rmc_dft_loop = max_rmc_dft_loop
        self._logger.info(f"max_rmc_dft_loop = {max_rmc_dft_loop}")

        _run_rmc_vasp_prepared(
            self._rmc,
            self._dft,
            cfg_name=self._cfg_name,
            element_info=self._config.element_info,
            mode=mode,
            max_rmc_dft_loop=max_rmc_dft_loop,
            logger=self._logger,
        )

    @staticmethod
    def poscar2cfg(
        cfg_name: str,
        poscar_name: Optional[str] = None,
    ) -> bool:
        # CFG ファイルを作る
        """POSCAR 形式の初期構造から、この計算の CFG を作る。

        Args:
            cfg_name: 出力ファイル <cfg_name>.cfg の基底名。
            poscar_name: 入力ファイル名。省略すると POSCAR。

        Returns:
            CFG の書き出しに成功すると True、入力が見つからないか読み込めない場合は False。

        Raises:
            ValueError: 入力の格子、倍率、座標または原子数の記述が不正な場合。
            OSError: 出力 CFG を開くか書くことができない場合。
        """
        return poscar2cfg(poscar_name=poscar_name, cfg_name=cfg_name)


globals().update(
    {
        "RmcPot": RmcPot,
        "RmcPotLog": RmcPotLog,
        "Vasp": Vasp,
        "VaspLog": VaspLog,
    }
)


if __name__ == "__main__":
    _logger = XLogger(log_level="debug", logger_name="rmc_vasp_run")

    _config = Config("config.yml")
    # rmc_dft = RmcDft(
    #     rmc_code="RmcPot",
    #     dft_code="Vasp",
    #     cfg_name="aaa",
    #     max_rmc_dft_loop=5,
    #     _logger=_logger,
    # )

    rmc_vasp_script(logger=_logger, config=_config)
