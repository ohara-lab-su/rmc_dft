# RMC-DFT 実行チュートリアル

[![en](https://img.shields.io/badge/lang-en-red.svg)](https://ohara-lab-su.github.io/rmc_dft/en/tutorials/rmc_dft.html)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](https://ohara-lab-su.github.io/rmc_dft/ja/tutorials/rmc_dft.html)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Frmc_dft-181717?logo=github)](https://github.com/ohara-lab-su/rmc_dft/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/rmc_dft/ja/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/index.ja.html)

`rmc_dft install run` で統合設定を配置します。実行処理はパッケージ内の `rmc_dft.runners` にあり、作業ディレクトリに用意するファイルは設定、計算入力、必要な init です。

> 対象: **rmc_dft v0.8.0 以降**
>
> `rmc_vasp_script.py` による通常の RMC → VASP → RMC → VASP ... の自動実行と、`rmc_init_N.py` / `rmc_vasp_init_N.py` の使い方を説明します。

## 1. 基本動作

`rmc_vasp_script.py` は RMC と VASP を交互に実行します。

概念的には、

```text
RMC
 |
 v
DFT(VASP)
 |
 v
RMC
 |
 v
DFT(VASP)
 |
 ...
```

です。

RMCで得た構造をVASPへ渡し、VASPで得た構造を次のRMCへ戻します。

通常・手動のスクリプトは `rmc_dft.runners.run_rmc()` と `rmc_dft.runners.run_vasp()` を呼びます。RMC の退避は `RmcPot.postprocess()` から `RmcPotLog.backup_result()` を呼び、VASP の退避は `Vasp.postprocess(log_dir=...)` から `Vasp.backup()` を経由して `VaspLog.backup_result()` を呼びます。どちらも退避が終わってから次の計算に渡す構造を変換します。

## 2. 通し番号

RMC と DFT は、計算1回ごとに **共通の通し番号** を1つ進めます。同じ種類の計算を連続しても同じ規則です。

例えば、

```text
log0_rmc
log1_dft
log2_rmc
log3_dft
log4_rmc
log5_dft
```

のように進みます。

作業ディレクトリ直下の `logN_rmc` と `logN_dft` の最大番号に1を加えます。履歴がなければ0から始めます。表示は既存の最も広いゼロ埋め幅に揃え、必要な桁数まで拡張します。例えば `log07_dft` の次に RMC を実行すると `log08_rmc` になり、対応する init は `rmc_init_8.py` です。runner が決めた退避先をエンジンに渡します。

v0.4.11 で、RMC と DFT のペアに同じ番号を付ける方式から、段階ごとの通し番号に変わりました。通常起動も既存ログに続けて採番します。計算自体は `POSCAR0` から始めます。

## 3. 通常開始

通常開始は、

```bash
python -m rmc_dft.runners.rmc_vasp_script
```

です。

通常開始では、

```text
POSCAR0
   |
   +--> POSCAR
           |
           +--> initial CFG
```

を作成してRMCから開始します。

新規計算用の DAT は作業ディレクトリの `rmc_init.py` で生成します。通常は固定形式を使います。既存 DAT の再利用や、SNC/Qn などで自由形式が必要な場合は init で明示します。

同梱の PBS 例 `job_hpcs2024_node1.sh` と `job_hpcs2024_node2.sh` は、作業ディレクトリに `rmc_vasp_script.py` があればそのファイルを実行し、なければ `python -m rmc_dft.runners.rmc_vasp_script` でインストール済みの runner を起動します。どちらも次節の `restart` を指定できます。

Cartesian の POSCAR から CFG を個別に作る場合は、既存の変換スクリプトを使います。Direct の POSCAR に書き直す中間工程は不要です。第 2 引数は出力の基底名です。

```bash
python conv_poscar2cfg.py input.vasp aaa
```

## 4. restart

restart は、

```bash
python -m rmc_dft.runners.rmc_vasp_script restart
```

です。

最新の名前が `logN_rmc` なら次は VASP、`logN_dft` なら次は RMC です。ログは再開段階の判定に使います。restart は過去の退避先からファイルを復元しないため、VASP から再開する場合は作業ディレクトリの `POSCAR`、RMC から再開する場合は現在の CFG と必要な入力を確認してください。

連成中の RMC を Ctrl+C で止めると、RMC 本体の終了と退避を待ち、その回に退避した CFG がある場合は作業ディレクトリの CFG から次回用の `POSCAR` を作ります。変換に失敗した場合は警告を記録します。再開前に作業ディレクトリの構造を確認してください。

例えば `log08_rmc` までで中断した場合、更新済み CFG がその退避先にあり、作業用 `POSCAR` がその構造に対応していることを確認します。再開すると VASP を `log09_dft` で実行し、`rmc_vasp_init_9.py` があれば読み込みます。CFG の存在は構造が実際に更新されたことの確認にはならないため、更新を確認できない場合は再開前に構造を確認してください。

RMC・VASP の実行や構造の受け渡しに失敗すると、連成はその回で停止します。再開するときは、失敗した処理を確認し、作業ディレクトリに次の計算で使う構造と入力を用意してください。

ログ名は計算完了の証明にはなりません。たとえば RMC は中断時にも退避します。再開判定は採番と同じく、作業ディレクトリ直下の `logN_rmc` と `logN_dft` に一致するディレクトリだけを対象にします。同じ番号の RMC と DFT が混在する旧形式では、意図した再開段階を名前だけで特定できない場合があります。

restartだから init を無効にする、という特別な扱いはしません。

通常実行と同じ init 選択規則を使用します。

特に、番号付きVASP initを使っていない通常運用でも、restart後に通常の

```text
rmc_vasp_init.py
```

が適用されます。

## 5. 通常 init

通常の入力条件は、

```text
rmc_init.py
rmc_vasp_init.py
```

に記述します。

RMC run では `rmc_init.py`、VASP run では `rmc_vasp_init.py` が基本となります。

initファイルは各run直前にファイルから読み込まれるため、長時間のRMC-DFT実行中でも編集できます。

例えば実行中に、

```text
rmc_init.py
```

の `sigma` や `maximum move` を変更すると、そのファイルが次に使用されるRMC runで変更後の内容が読み込まれます。

VASP側も同様です。

## 6. 番号付き init

特定の通し番号だけ異なる条件で実行したい場合は、

```text
rmc_init_N.py
rmc_vasp_init_N.py
```

を使用します。

例えば、

```text
rmc_init_4.py
```

が存在すると、通し番号4のRMC runではこのファイルが使用されます。

同様に、

```text
rmc_vasp_init_5.py
```

があれば、通し番号5のVASP runで使用されます。

`N` はRMC番号やDFT番号ではなく、RMC/DFT共通の通し番号です。

## 7. 番号付き init の継続

番号付きinitには、

```python
CONTINUE_NUMBERED_INIT = False
```

があります。

### `False`

```python
CONTINUE_NUMBERED_INIT = False
```

の場合、その番号付きinitは現在runだけで使用します。

次の同種runでは通常initへ戻ります。

例えば、

```text
log4_rmc -> rmc_init_4.py
log5_dft
log6_rmc -> rmc_init.py
```

となります。

### `True`

```python
CONTINUE_NUMBERED_INIT = True
```

の場合、その番号付きinitを次の同種runでも継続して使用します。

例えば、

```text
log4_rmc -> rmc_init_4.py
log5_dft
log6_rmc -> rmc_init_4.py
log7_dft
log8_rmc -> rmc_init_4.py
```

となります。

その後、新しい番号付きinitが現れれば、そちらが使用されます。

## 8. init ファイルは動的に再読込される

`CONTINUE_NUMBERED_INIT=True` で `rmc_init_4.py` を継続している場合も、最初に読み込んだPythonモジュールを固定して使い続けるわけではありません。

各runで、

```python
runpy.run_path(...)
```

によりファイルを再読込します。

したがって、計算実行中に `rmc_init_4.py` を編集すると、次のRMC runでは編集後の内容が使用されます。

VASP 側も同じです。将来の番号に対応する init は、その段階の init 読込前に追加できます。実行中の段階には読み込み済みの条件が適用され、追加・編集は対象ファイルが次に読み込まれたときに反映されます。新しい番号付き init があれば、継続中の init より優先されます。プロセスを再起動したときは、基本名から選択を始め、次の番号に対応するファイルがあればそちらを使います。

退避先には生成後の DAT や INCAR が保存されます。標準の退避対象に番号付き init 自体は含まれないため、同じ条件を再現する際は使った init を作業側で保管してください。

## 9. RMC init と VASP init

RMC側では、

```python
rmc_dat.init(...)
```

で `*.dat` の初期入力を確定し、その後 `set_*()` で条件を設定します。

VASP側では、

```python
vasp_incar.init()
```

で `INCAR` の初期入力を確定し、その後 `set_tag()` で条件を設定します。

既存入力がある場合、それを初期状態として使用します。

initは既存入力を理由に無効化されません。

通常起動と手動シーケンスの継続は同じ交互実行ループを使います。再開後のループ回数は、起点のログ番号と独立して `max_rmc_dft_loop` で指定します。

## 10. RMCからVASPへの構造受け渡し

RMC終了後、

```python
shutil.copy(f"{config.cfg_name}.vasp", "POSCAR")
```

によって、RMC側から得たVASP形式の構造を次のVASP計算の `POSCAR` として使用します。

## 11. VASPからRMCへの構造受け渡し

VASP の `postprocess()` が VASP の出力を退避した後、RMC_DFT が CONTCAR を次の RMC 用の CFG に変換します。

この繰り返しによってRMCとDFTを交互に実行します。

## 12. 使い分け

通常は、

```text
rmc_init.py
rmc_vasp_init.py
```

だけで運用します。

途中の特定runで条件を変更したい場合だけ、

```text
rmc_init_N.py
rmc_vasp_init_N.py
```

を追加します。

一時的な変更なら、

```python
CONTINUE_NUMBERED_INIT = False
```

継続的な変更なら、

```python
CONTINUE_NUMBERED_INIT = True
```

を使用します。

実行ロジックを `rmc_vasp_script.py` に書き込むのではなく、計算条件とその継続指定を init 側へ置くのが v0.6.13 の基本方針です。
