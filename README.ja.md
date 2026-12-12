# rmc_dft

[![en](https://img.shields.io/badge/lang-en-red.svg)](./README.md)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](./README.ja.md)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Frmc_dft-181717?logo=github)](https://github.com/ohara-lab-su/rmc_dft/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/rmc_dft/ja/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/index.ja.html)

`rmc_dft` は、実験データに合う構造を RMC_POT で生成し、VASP でエネルギー・原子間力に基づいて緩和する反復計算を制御します。

## パッケージの役割

| パッケージ | 担当 |
| --- | --- |
| `rmc_dft` | RMC と VASP の構造受け渡し、反復、再開、手動シーケンス、統合設定と解析例 |
| [`rmc_util`](https://ohara-lab-su.github.io/rmc_util/ja/) | RMC_POT の DAT・FNC・TOP 入力、単独実行、ログ・FIT・HST・PPCF 解析 |
| [`vasp_util`](https://ohara-lab-su.github.io/vasp_util/ja/) | VASP の入力作成、単独実行と保存、POSCAR・OUTCAR・軌跡の読み取りと構造解析 |

RMC_POT と VASP の機能は、元の `rmc_dft` から段階的に分離されました。新しいコードでは各機能を提供元から読み込みます。分離前のクラスおよびサブモジュールは `rmc_dft.rmc_pot` と `rmc_dft.vasp` から参照できます。

```python
from rmc_dft import Config, RmcDft
from rmc_util import RmcPot, RmcPotDat
from vasp_util import Vasp, VaspIncar, VaspPoscar
```

VASP→CFG は `rmc_dft.util`、CFG→VASP は `rmc_util.util` が担当します。`poscar2cfg()` は `VaspPoscar` で POSCAR 形式を一度読み、Cartesian 指定のときは既存の座標変換で分率座標に揃えます。半格子への換算、座標の `2x − 1`、型順と CFG v3 の出力書式は、分離前のコードを `poscar2cfg()` 内で使います。逆方向の `rmc_util.util.cfg2poscar.cfg2poscar()` は、旧版と同じ一つの関数で CFG を読み、半格子と中心基準座標を換算し、VASP4／VASP5 の Direct 形式を名前付き `.vasp` に書きます。RMC-DFT の runner が、RMC の結果を退避した後、そのファイルを次の VASP 用 `POSCAR` に配置します。旧 `rmc_dft.rmc_pot` と `rmc_dft.vasp` は各パッケージのクラスと旧サブモジュールへの import を維持します。

通常起動と手動シーケンスからの継続は同じ交互実行ループを使います。設定済み入力を使う従来の `RmcDft.run()` も、同じ runner に実行順と共通採番を委譲します。番号付き init と `restart` は通常・手動の起動入口で扱います。

## インストールとスクリプトの配置

Python 3.10 以上が必要です。連携計算を行う場合は RMC_POT と VASP の実行環境も別途用意してください。

```bash
pip install rmc-dft
rmc_dft install list
rmc_dft install run
```

`list` は同梱ファイルをカテゴリ付きのパスと1行の用途説明で表示します。`install <カテゴリ>` は指定カテゴリの中身をカレントディレクトリへコピーします。カテゴリは `analyze`、`check`、`edit`、`job`、`make`、`plot`、`run`、`tools` です。`install all` はカテゴリ別のディレクトリを作って全ファイルをコピーします。コピー単位はカテゴリです。コピー先に同名ファイルがある場合は配置前に中止します。上書きする場合は `--force` を指定します。

単独の RMC 結果を描画する `plot_fit.py`、`plot_hst.py`、`plot_ppcf.py`、`plot_ppcf2.py` は `rmc_util` 0.1.12 で配置できます。複数 run の比較や RMC–VASP の収束履歴を描画するスクリプトは `rmc_dft install plot` にあります。

## 統合計算の準備と起動

1. `rmc_dft install run` で配置した `config.yml` に構造名、実験データ、実行バイナリ、VASP の実行方法を設定します。新規計算では `POSCAR0`、RMC の実験データ、VASP の INCAR・KPOINTS・POTCAR を準備します。
2. 新規計算では `rmc_init.py` の `run_rmc_init()` で DAT を生成します。v0.7.15 以降、通常・手動 runner の新規 DAT の既定は固定形式です。既存 DAT を使う場合は init で明示し、SNC/Qn のように自由形式が必要な場合は形式と該当設定を選びます。VASP の条件を設定する場合は `rmc_vasp_init.py` に `run_vasp_init()` を用意します。`rmc_util` の `rmc_init.py` と `vasp_util` の `vasp_init.py` は準備の出発点にできます。VASP 側のファイルは統合 runner が読む名前 `rmc_vasp_init.py` で置きます。`scripts/run/` には統合用の init は含まれません。
3. 作業ディレクトリから次のコマンドで起動します。

```bash
python -m rmc_dft.runners.rmc_vasp_script
```

RMC_DFT の runner は RMC の CFG を次の VASP 用の `POSCAR` に渡し、VASP の `CONTCAR` を次の RMC 用の CFG に変換します。RMC_DFT が共通の通し番号を選び、RMC と VASP が各自の結果を `logNN_rmc` と `logNN_dft` に退避します。同じモジュールに `restart` を渡すと、採番対象の最新ログディレクトリ名から再開段階を選びます。番号付き init（`rmc_init_N.py`、`rmc_vasp_init_N.py`）は対応する run の直前に読み込まれ、`CONTINUE_NUMBERED_INIT` で後続 run への適用を指定できます。

手動シーケンスでは `rmc_vasp_script_sequence_dat.py` の `manual_sequence` と `continue_rmc_dft` を編集し、`python -m rmc_dft.runners.rmc_vasp_script_sequence` で起動します。各番号付き init も作業ディレクトリに用意します。

長時間の計算中に次回の条件を投入するには、次の通し番号に対応する init を対象段階の開始前に追加します。手動シーケンスは起動時に実行順を読み、各 init の内容は段階の直前に読みます。再開前には最新ログと次の段階に必要な作業ディレクトリの構造を確認してください。 [採番・再開・動的な入力切替](docs/ja/tutorials/rmc_dft.md)

`RmcDft` クラスは交互実行の Python API です。上記 runner が番号付き init、restart、手動順序を管理します。設定できるバックエンドの実装は RMC_POT と VASP です。将来的には別の RMC コードや、機械学習ポテンシャルによる緩和を選択できる構成を目指しています。

RMC を Ctrl+C で止めた場合は、その回の CFG の退避と作業用 `POSCAR` の更新を確認してから `restart` を指定します。例えば `log08_rmc` の次は `log09_dft` です。手動実行ではリストの先頭を `rmc_vasp_init_9.py` に変更して再開します。番号付き init のソースはログに自動で退避されません。

## 既存サンプルの利用

一部の解析・制約生成例は移行途中です。`analyze/` と `check/check_rmc_*.py` は旧 RMC サブモジュールのパスを使えます。`make/make_analyze_qn.py` と `make/make_qn_fnc_top.py` には別途 `qn` モジュールへの参照が残っています。`job/` の PBS 例はクラスタ固有の設定を持ちます。作業ディレクトリに起動ファイルがあればそれを使い、なければインストール済みの `rmc_dft` runner を起動します。

## ドキュメント

- [チュートリアル](https://ohara-lab-su.github.io/rmc_dft/ja/tutorials/index.html)
- [API](https://ohara-lab-su.github.io/rmc_dft/ja/api/modules.html)
- [変更履歴](./CHANGELOG.ja.md)
