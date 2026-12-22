# rmc_dft 開発引継書

## 現行版と実装・配布の構造

v0.8.1 の比較基準はタグ `v0.8.0`（`239a735`）。インストーラと解析例の型注釈を整理した。
TOML は `rmc-dft 0.8.1`、Python 3.10 以上、依存は `rmc-util>=0.2.0` と `vasp-util>=0.1.0`。統合運用の比較基準は VASP 分離コミットの直前 `b4123ac`（v0.7.10）の `example/`。過去の調査節のブランチ・ZIP・検証記録とは区別する。

| 場所 | 役割 |
| --- | --- |
| [src/rmc_dft/](src/rmc_dft/) | 統合設定の `Config`、準備済みのオブジェクトで連成を起動する `RmcDft`、配布用 `install.py`。直下の `rmc_pot_dat_top.py` は統合側にある別実装で、`rmc_pot.rmc_pot_dat_top` の互換 import と区別する。 |
| [runners/](src/rmc_dft/runners/) | `rmc_vasp_script.py` が通常起動と共通ループ、`rmc_vasp_script_sequence.py` が手動順序、`run_rmc.py`・`run_vasp.py` が各段階の実行と変換の呼び出し。runner から `RmcDft` を逆 import しない。 |
| [util/](src/rmc_dft/util/) | POSCAR/CONTCAR→CFG の実装、CFG→VASP の再公開、共通採番・再開判定・終了確認。作業用 POSCAR の配置、バックアップ、前処理・後処理は該当の呼び出し元に置く。現行の入口は `util/` パッケージ。 |
| [rmc_pot/](src/rmc_dft/rmc_pot/)・[vasp/](src/rmc_dft/vasp/) | 旧名前空間にそれぞれ `rmc_util` と `vasp_util` のクラス・サブモジュールを再公開する。新しい処理は原則として実装元を利用する。 |
| [scripts/](scripts/) | `analyze`、`check`、`edit`、`job`、`make`、`plot`、`run`、`tools` の8カテゴリが配布対象。`install list` は一覧、`install run` は統合設定・変換・手動順序例を配置。統合用 `rmc_init.py`・`rmc_vasp_init.py` は作業側で準備する。 |
| [example/](example/)・[example_input/](example_input/) | 現行ツリーでは `example/fnc/` に制約・旧変換資料、`example_input/` に Hg・FeSi などの入力例。旧版の起動スクリプト参照は `git show b4123ac:example/<file>` で行う。 |
| [docs/ja/](docs/ja/)・[docs/en/](docs/en/) | 実行順、番号付き init、構造受け渡し、再開を同じ仕様で説明する。[通常起動](docs/ja/tutorials/rmc_dft.md)、[手動シーケンス](docs/ja/tutorials/rmc_dft_sequence.md)、[変更履歴](CHANGELOG.ja.md)。 |

### 次に変更・検証するときの基準

1. 通常は `POSCAR0` を基に初期 CFG を作成し、段階ごとに通し番号を一度決め、ログ名・表示番号・init に使う。履歴なしなら 0、以後は両種の最大番号+1。手動で RMC を続けても `log08_rmc` → `log09_rmc` → `log10_dft` と進む。これらの選択と表示番号は旧例と模擬比較済み。
2. 通常では番号付き init を段階直前に読み直し、将来分の追加・編集を次の選択に反映する。`CONTINUE_NUMBERED_INIT` は同じ種別の次段での継続。手動の実行順リスト自体は起動時に一度読む。`continue_rmc_dft` で通常ループへ移る場合も選択状態を引き継ぐ。番号付き init のソースの退避は自動ではない。
3. RMC→VASP は収集・退避 → CFG から作業用 POSCAR → HST 集計。VASP→RMC は収集・退避 → 緩和構造の保存 → CONTCAR から CFG。旧 `POSCAR.bak` は廃止し、結果は番号付きログに保存する。段階の失敗時は次の計算を起動しない。
4. Ctrl+C 後は RMC 本体の停止を待ち、CFG を退避して次回用 POSCAR を作る。実際の SIGINT を送り、遅れて CFG を書く模擬子プロセスで、`log08_rmc` の更新済み CFG が通常・手動の `log09_dft` に渡り、VASP 側の CONTCAR が次の CFG になることを確認済み。手動の再開は済んだ項目を除き `rmc_vasp_init_9.py` から並べる。再開判定はログ名、次段の入力は作業ディレクトリの構造に依存するので、保存された CFG が実際に更新されたかは別途確認する。
5. 単独・通常・手動を同じ条件で照合し、分離前のコード・数式・コメントと設定例を尊重する。依頼に必要な差分だけを作る。日英 Pages のローカル生成は確認済み。実 RMC_POT・VASP・PBS と公開反映はこれらの検証とは別。

<!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

配布スクリプトを直接起動する場合は、PATH 上の `python` を使う。

## 過去の調査対象とリリースの境界

- 作業ブランチは `develop_nakada`、調査開始時の HEAD は `4180f25`。ソース、サンプル、日英 README・変更履歴、Pages の入口と全チュートリアル、配布・Pages ワークフローを確認した。
- 比較元はローカルの `v0.7.10`、`v0.7.12`（`35f0acb`）、`v0.7.13`（`70e0dc8`）および現行作業ツリー。タグ v0.7.13 と調査開始時の `4180f25` のツリー差は `.gitignore`。v0.7.11 を名乗る変更は履歴内で取り消されている。
- PyPI は v0.7.14 を 2026-11-26 に公開済み。配布物の公開元コミットはローカルタグと同じ `0b15397`。単独 RMC 描画4本の削除、インストーラと文書の更新は v0.7.14。新規 DAT を固定形式にする runner の変更と文書・Pages 設定の更新は次の未公開版 v0.7.15 に記載した。
- 関連資料は提供された `../rmc_util.zip`（ソースの宣言 v0.1.12）と `../vasp_util.zip`（v0.0.9）。ZIP 内のソース、配布設定、説明資料を照合した。例やアーカイブに残る履歴上の名前は、現行環境の公開 API と照合する。

## パッケージの境界と呼び出し経路

| パッケージ | 主な責務・入口 |
| --- | --- |
| `rmc_util` | RMC_POT の DAT fixed/free、SNC・FNC・TOP、CFG 変換、RMC 実行、ログ・HST・FIT・PPCF。単独実行は配布される `rmc.py`、`rmc_init.py`、`config.yml` から `rmc_util.runners.run_rmc` を呼ぶ。 |
| `vasp_util` | INCAR・KPOINTS・POTCAR、VASP 実行とバックアップ、OUTCAR、POSCAR・軌跡・周期セル解析。単独実行は `vasp.py`、`vasp_init.py` と作業ディレクトリの `config.yml` を用い、`vasp_util.runners.run_vasp` を呼ぶ。ZIP の配布設定では `config.yml` はコピー対象外。 |
| `rmc_dft` | 統合 `Config`、通常 runner と手動 sequence、計算間の構造受け渡しと restart、統合解析例。Packmol の例は `packmol_util` に委譲する。 |

通常 runner は `src/rmc_dft/runners/rmc_vasp_script.py`。開始時は `POSCAR0` → `POSCAR` → CFG と変換する。RMC と VASP の各 runner に RMC_DFT が選んだ退避先を渡し、それぞれのクラスがログと結果を退避する。成功後、RMC_DFT が CFG → POSCAR または CONTCAR → CFG の受け渡しを行う。CFG→VASP は分離前の一体実装を `rmc_util.util.cfg2poscar` で使う。VASP→CFG は `vasp_util.VaspPoscar` が入力を読み、`rmc_dft.util.poscar2cfg` の旧式と書式で CFG を書く。標準 init と番号付き init は `runpy.run_path()` で読み直す。`rmc_vasp_script_sequence.py` は `rmc_vasp_script_sequence_dat.py` の `manual_sequence` を同様に読み、各 init の番号を次のログ番号と照合する。`continue_rmc_dft` が真なら標準ループへ進む。両 runner が新規 DAT を生成するときの既定は固定形式。既存 DAT は実際の形式を読み、自由形式が必要な場合は作業ディレクトリの init で明示する。

`RmcDft` は `RmcPot` と `Vasp` のインスタンスを持つ交互実行 API。交互実行と共通採番は runner に委譲する。通常・手動 runner とともに `logNN_rmc` と `logNN_dft` の通し番号を使う。統合 runner の restart は `util/check_restart_rmc_vasp.py` が最新名から段階を選ぶ。実ファイルの終了判定は別の `check_rmc_and_vasp.py` にあり、旧候補の `check_restart_rmc_vasp_.py` も残る。

## 分離が残している具体的な課題

1. **互換 import と配布サンプル**。直下のクラス名に加え、`rmc_dft.rmc_pot` と `rmc_dft.vasp` から分離前のサブモジュールを再公開する。`check_rmc_chi.py`、`check_rmc_finalized.py`、`analyze_sio2_qn.py`、`analyze_zeolite.py` と GROMACS TOP の例にある旧 RMC import が解決することを確認した。解析・制約生成例の一部は別途 `qn` も使う。
2. **重複実装と設定**。POSCAR/CFG の変換本体はそれぞれ `rmc_dft.util.poscar2cfg` と `rmc_util.util.cfg2poscar` に置く。`rmc_dft.py` や両単独パッケージの旧名は同じ変換を呼ぶ。`rmc_dft.rmc_pot_dat_top` と `rmc_util.rmc_pot_dat_top` は実装差分のある別ファイルで、変換経路とは別。3パッケージの `Config` とログ採番の公開入口もそれぞれ残る。
3. **統合雛形と計算検証**。`scripts/run/` は `config.yml`、手動順序と変換・構造作成例を配布する。統合の `rmc_init.py` と `rmc_vasp_init.py` は利用者側で準備する。PBS 例は旧ローカル起動ファイル、またはインストール済みの runner を起動する。runner に渡す統合設定、初期化、restart、sequence から標準ループへの復帰、途中停止とログ採番を実データで確認する作業が残る。
4. **依存関係と Pages**。ZIP の `vasp_util.vasp` は import 時に ASE を必要とする。依存パッケージの配布設定に ASE がなかったため、統合パッケージの依存に追加した。所有元の `vasp_util` 側への反映は別途扱う。v0.7.15 の Pages CI は `pip install .` でパッケージと Sphinx の依存関係を導入してから autodoc を実行する。共通の `docs/conf.py` は `pyproject.toml` から版番号を読み込む。以前のローカルビルドでは docstring の書式と重複 API の診断が出ており、公開時はページ生成と API 本文の掲載を確認する。
5. **作図スクリプトの移行**。v0.7.14 の配布対象から外れた `plot_fit.py`、`plot_hst.py`、`plot_ppcf.py`、`plot_ppcf2.py` は ZIP の `rmc_util` v0.1.12 が配布する。複数 run 比較・統合収束の作図は `rmc_dft` が配布する。ZIP v0.1.12 の一覧コマンドは `rmc_util list`、`vasp_util` v0.0.9 は `install` で一括配置。今回の `rmc_dft install list` を確認する際に、二つの関連パッケージのコマンド名まで同じと仮定しない。

## 今回の確認

- v0.7.15 の準備では、TOML と Sphinx が同じ版番号を返すこと、Pages が依存関係の導入後にビルドする設定であること、配布指定が追跡済みスクリプト40件と一致することをローカルで確認した。

- v0.7.15 向けの先行検証記録では、両 runner の DAT 構築箇所で、新規の固定形式生成と、保存済み `#003` の内容を保持した読み込みをメモリ上で確認した。`make_qn_snc.py` は3件の `[ SNC ]` を持つ自由形式を生成した。RMC・VASP の統合実行は未確認。

- Python 3.12 で sdist から wheel をビルドし、テンポラリ環境へ導入。配布物の40ファイルを作業ツリーと照合した。CLI で列揃え、一覧表示時の書き込みなし、`install all` のカテゴリ構造、`install run` の既存ファイル保護と `--force` を確認した。
- 2つの ZIP のソースを使い、統合 runner と各依存 runner、TOP/FNC API の import および呼び出しシグネチャを確認した。RMC_POT、VASP、Packmol の実計算、PBS、サンプルの全件実行は未検証。
- v0.7.14 の準備時に Sphinx で英語ルート、`/en/`、`/ja/` をローカル生成した。三つのビルド合計で診断が 27 件から 15 件に減り、残りは旧ソースと共通だった。v0.7.15 は未公開で、今回の Pages ワークフローの実行は未確認。コミットとリリースは利用者が行う。

## 維持する記憶

### グローバル

- 配布可能な雛形の一覧 CLI を追加する場合は、`<module> install list` でファイル名と1行の用途を固定列で表示する。一覧は配布物を参照し、コピー処理と対象を共有する。旧 CLI の引数や配置先はプロジェクトごとに確認する。
- 日英の README・変更履歴・Pages は日本語を基準に揃える。変更履歴はタグの実ファイル、現在のコミット、ステージ済み変更と未ステージの差分を照合し、作業版と実際の公開状態を区別する。
- 配布処理を変更したときは sdist と wheel に含まれる実ファイルを確認し、インストール済みのコマンドで配置結果を検証する。雛形のコピーと計算の実行は別に扱う。

### rmc_dft 専用

- 旧 `rmc_dft` を起点とした3パッケージ。RMC_POT は `rmc_util`、VASP は `vasp_util`、両者の統合は `rmc_dft` が担当する。重複実装と一部の再公開が残る。
- 通常・手動 runner は `rmc_dft.runners`。編集対象の `config.yml` と `rmc_vasp_script_sequence_dat.py` は `install run` で配置する。init 名、実行番号とログ名は後方互換に関わる。
- v0.7.14 のインストーラは8カテゴリをコピーする。`list` は項目単位で示すが、コピー単位はカテゴリまたは `all`。単独 RMC 描画4本は提供 ZIP の `rmc_util` v0.1.12 に移った。

## v0.8.0 の採番・継続の根拠

分離前のローカル v0.2.1 の起動例ではループ単位の `logN` を作成し、v0.4.11 の変更履歴で RMC と DFT のペア番号から段階単位の通し番号へ移行した経緯を確認した。分離前 v0.6.1 の起動例は共通番号を計算し、退避先決定を各 runner に任せる構成だった。現行の連成 runner は通し番号を一度選び、番号付き init と退避先に共用する。

連成中に RMC を Ctrl+C で止めた場合は、RMC 側がその回の CFG を退避したあと、連成側が作業用 CFG を次回の `POSCAR` に渡す。退避先に CFG がある場合に変換を試み、失敗は警告に残して中断を返す。単独の RMC は CFG の退避までを担う。RMC の通常連成・手動シーケンスでは、分離前と同じ `finally` 内で退避直後に CFG→POSCAR を呼ぶ。HST の読み取り・集計はその後。VASP は成功時に結果収集・退避、緩和構造の保存、CONTCAR→CFG、終了ログの順に実行する。単独 RMC・VASP のログ退避は明示指定で行う。

通常・手動の連成スクリプトは、分離前の起動例と同じ名前の `rmc_dft.runners.run_rmc()` と `rmc_dft.runners.run_vasp()` を呼ぶ。各関数は一段階分の実行と次段階への構造の受け渡しを管理する。

単独の `vasp_util/scripts/vasp.py` は `vasp_util.runners.run_vasp()` を呼ぶ。通常・手動の RMC-DFT スクリプトは `rmc_dft/src/rmc_dft/runners/` にあり、同名の連成用 `rmc_dft.runners.run_vasp()` を呼ぶ。両者が使う `Vasp.run()` は VASP の外部実行を担当する。RMC-DFT の `postprocess_rmc()` と `postprocess_vasp()` が、それぞれ各エンジンの `postprocess()` と次段階への構造変換を順に呼ぶ。通常・手動の入口とクラス API がこの二つの関数を共用する。

`RmcDft.run()` は設定済み入力を使う旧 API として残し、クラス内の独自ループを廃止した。通常起動、手動シーケンスからの継続、旧 API は `rmc_vasp_script.py` の同じ交互実行・採番ループを通る。起動スクリプト間で再開の判定と初期構造生成を共用する。単独 runner は自分の計算種別のログから採番する。

依存は通常・手動スクリプトと `RmcDft` クラスから runner へ、runner から `util` と各エンジンへ向く。初期 CFG はスクリプトが `util.poscar2cfg()` を直接呼んで作る。runner は RMC の退避後に `util.cfg2poscar()` で .vasp を書き、そのあと作業用 POSCAR へコピーする。クラスから起動した場合も同じ runner の後処理を通る。

RMC の退避経路は `RmcPot.postprocess()` → `RmcPotLog.collect_result()`、続けて `RmcPotLog.backup_result(log_dir=..., cfg_name=...)`。連成側はその退避の直後に CFG→POSCAR を行い、通常・手動の runner ではその後に `RmcPotHst` を読む。VASP の経路は `Vasp.postprocess(log_dir=...)` → `VaspLog.collect_result()` → `Vasp.backup(log_dir=...)` → `VaspLog.backup_result(log_dir=...)`。次に `CONTCAR` を `POSCAR` と名前付き `.vasp` に保存し、連成側が CFG を作る。VASP では退避を先に行うことで、計算に使った入力 `POSCAR` が退避先に残る。両方の `backup_result()` の本体とコメントは分離前と一致する。

単独 runner は、RMC は `postprocess=True`、VASP は `postprocess_mode=True` を指定した場合に退避する。退避先を省略した場合は対応する段階のログ番号を選ぶ。VASP は退避後に次回用 POSCAR と名前付き .vasp を作成する。RMC-DFT では従来どおり各段階に退避先を明示し、RMC の CFG を退避してから次回用 POSCAR を作る。

連成で RMC・VASP の実行、VASP の後処理、または構造の受け渡しが失敗した場合は、その起動での実行を停止する。旧版の一部では失敗を見落として古い構造で次段へ進む経路があったため、現行の停止を維持すると確定した。

通常連成・手動シーケンス・手動から通常ループに移行した場合を模擬実行し、更新後の CFG が `log08_rmc` に退避され、次の `log09_dft` がその構造から始まることを確認した。RMC の退避対象28件と VASP の10件はそれぞれの分離前と一致した。

再開は採番と同じ `logN_rmc` と `logN_dft` のディレクトリを見て最新の段階を選ぶ。分離前には条件外の名前や通常ファイルを拾う場合があったが、再開側の走査を採番と共通にした。入力の復元や完了判定は行わない。通常ループは init を段階の直前に再読込する。手動シーケンスの順序は起動時に読み、番号付き init の内容は段階ごとに読む。番号重複を含む旧ログと中断後の再開は、最新ログ名と作業側の入力を確認して扱う。詳細は [通常実行](docs/ja/tutorials/rmc_dft.md) と [手動シーケンス](docs/ja/tutorials/rmc_dft_sequence.md) を参照。

公開時は `rmc_util` 0.2.0 と `vasp_util` 0.1.0 を先に配布する。RMC_DFT 0.8.0 は両版以上を要求し、Pages の workflow はビルド前にこの依存関係をインストールする。

現行の3作業ツリーから sdist と wheel を生成し、配布メタデータの版と依存関係を確認した。一時環境に入れた wheel で単独 import と連成側の互換 import、等価な Direct／Cartesian 入力からの CFG のバイト一致、共通採番と再開段階を確認した。計算エンジンを置き換えた模擬実行では、RMC 中断後に更新済み CFG を `log08_rmc` に退避し、その構造を `log09_dft` の VASP に渡した。VASP 側が返した CONTCAR から次の RMC 用 CFG を作るところまで確認した。実エンジンでの計算、PBS、公開反映は未確認。Qn 0.0.2 の直接依存は `rmc-util>=0.2.0`。

VASP 分離直前の `example` から、採番、番号付き init の優先と再読込、継続時に必要な作業側の入力を説明するコメントを対応する起動スクリプトと手動シーケンス設定に反映した。コメントの変更前後で実行部分のトークンと構文木が一致することを確認した。PBS 例は作業側の旧起動ファイルがなければインストール済みの runner を起動する。日英ガイドにも両方の経路を記載した。PBS 実機での動作は未検証。

CFG→VASP は RMC 分離前 v0.6.13 の `cfg2poscar()` を復元した。元の CFG 読み取り、物理座標の換算、VASP4/VASP5 の出力を同じ関数に置き、元のコメントとコメントアウト行を引き継いだ。分離前の POSCAR→CFG の出力と現行 Direct・Cartesian の出力、および移動前後の CFG→VASP4/VASP5 の出力をバイト単位で照合した。単独後処理と模擬連成で、ログ退避、2段階の構造受け渡し、VASP 入力 POSCAR の番号付きログへの退避を確認した。

2025-10-29 保存版、RMC 分離前 v0.6.13、VASP 分離直前 b4123ac を参照した。元の CFG 入出力のセクションとコメントを対応箇所に引き継いだ。単独用の公開互換入口は保ち、配布の変換 CLI と VASP クラスの明示変換は共通の `rmc_dft.util` を直接呼ぶ。FNC の SiO2 サンプルは当時の変換スクリプトを保持する。添付 CFG を Si, O 順で VASP5 に書き、旧スクリプトと現行変換を一時ディレクトリで比較した。添付の .vasp は VASP4 形式。

POSCAR→CFG の本体は `rmc_dft.util.poscar2cfg.poscar2cfg()`、名前付き .vasp への逆変換は `rmc_util.util.cfg2poscar.cfg2poscar()` に置く。`RmcDft.poscar2cfg()`、`contcar2cfg()`、`vasp2cfg()` は同じ本体を呼ぶ。旧 `rmc_dft.util.cfg2poscar` は `rmc_util` の関数を再公開する。作業用 POSCAR へのコピーは、変換に成功した後で runner など必要な呼び出し元が行う。 `RmcPot.cfg2poscar()` は削除した。既存の呼び出しは `rmc_util.util.cfg2poscar.cfg2poscar()` に変更し、必要な場合は変換成功後に作業用 POSCAR へコピーする。`POSCAR.bak` の生成は廃止した。

`RmcDft.poscar2cfg(cfg_name, poscar_name=None)` の引数順を分離前に戻した。旧 `convert_to_cfg(poscar_name, cfg_name)` の公開名は廃止した。移行時は `poscar2cfg(cfg_name=..., poscar_name=...)` を使う。

### 構造形式の読み書きと変換の実装元

| 処理 | 実装元 |
| --- | --- |
| POSCAR／CONTCAR の読み込みと座標モードの判定 | `vasp_util.vasp_poscar.VaspPoscar._read_poscar()`。格子と Cartesian 座標への倍率適用は読み込み側で行い、座標の変換は既存の `conv_cartesian_to_direct()` に渡す。 |
| 分率座標から RMC_POT CFG を書き出す | `rmc_dft.util.poscar2cfg.poscar2cfg()`。VASP 分離直前 b4123ac の換算式、半格子、ヘッダー、型と座標の出力順を同じ関数内で使う。座標の取得は既存の `VaspPoscar` に渡す。 |
| CFG → VASP4/VASP5 の Direct ファイル | `rmc_util.util.cfg2poscar.cfg2poscar()`。分離前と同じ関数で CFG ヘッダー、半格子、型、座標を読み、格子を2倍、座標を `x / 2 + 0.5` に換算し、VASP 出力を書き出す。 |
| Thomas ポテンシャル用の原子系 CFG 読み込み | `rmc_util.util.cfg2poscar.read_atomic_cfg_structure()`。RMC 単独の入力検査を含む既存の読み取りを使う。 |
| POSCAR → CFG の互換入口 | `contcar2cfg()` と `vasp2cfg()` は入力名を選び、同じ `poscar2cfg()` を呼ぶ。 |

`conv_cfg2poscar.py`、距離分布スクリプト、`rmc_util/scripts/cfg2poscar.py` は `cfg2poscar()` を呼び、成功したら作業用 POSCAR にコピーする。SiO₂ の Qn 解析は生成した .vasp を直接読む。従来のクラス・モジュールの明示変換 API は薄い委譲として残す。単独パッケージ本体には相手パッケージへの直接 import がなく、旧変換入口の実行時だけ RMC-DFT の util を参照する。

分離直前の POSCAR→CFG と RMC 分離前の CFG→VASP4/VASP5 の出力を、同一入力でバイト単位で照合した。現在の Cartesian 入力は正の一様倍率、負の目標体積、3成分倍率、倍率1について、Selective Dynamics の有無を含めて Direct 入力と比較した。`example/fnc/SiO2_03/` には旧方式の独立した変換スクリプトが2本残る。この比較の参照に使える形で残し、配布 CLI と現行 runner は上記の変換を使う。

## インストール済みの配布版を確認する

<!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

`rmc_dft.__version__` と `rmc_dft.version` の `version()` は、
導入済みの `rmc-dft` の配布メタデータから版を返す。版番号は
`pyproject.toml` の `[project].version` で管理する。配布メタデータが
見つからないソースツリーでは `None` を返す。
