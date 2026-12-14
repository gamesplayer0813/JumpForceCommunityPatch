# 開発環境

[English](DEVELOPMENT.md) · [简体中文](DEVELOPMENT.zh-CN.md) · [繁體中文](DEVELOPMENT.zh-TW.md) · [日本語](DEVELOPMENT.ja.md)

[ホーム](../README.ja.md) · [テスト計画](ROADMAP.ja.md) · [言語設定](LANGUAGES.ja.md)

> **Steam 3.02 · ビルド `8523149`**。別のランチャーが既にある環境で Steam から起動し、一時パッケージの反映を確認しました。標準ランチャーのみの環境は未確認です。後片付けが済むまでコンソールを開いたままにし、生成した PAK を手動で配置しないでください。

## Windows 11 x64

Windows 11 x64 クライアントと、所有・インストール済みの Steam 版 JUMP FORCE が対象です。ゲームファイル、DLC、DLC キャラクターの解放ツールは提供しません。DLC にはご自身の Steam アカウントで利用権が必要です。

Git と x64 版 CPython 3.11～3.14 を使います。メニュー用の依存パッケージは `requirements-menu.txt`、任意のオープニング短縮用は `requirements-intro.txt` にあります。UAssetGUI には [.NET Desktop Runtime 8 x64](https://dotnet.microsoft.com/en-us/download/dotnet/8.0) が必要です。フィードバックとテストの記録はブラウザーで開けます。

```powershell
git clone https://github.com/gamesplayer0813/JumpForceCommunityPatch.git
Set-Location JumpForceCommunityPatch
python -m pip install -r requirements-menu.txt
python -m pip install -r requirements-intro.txt
python -m jfcp setup
python -m jfcp doctor
python -m jfcp probe
python -m jfcp snapshot
```

自動検出できない場合は `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` の例に従い、`JUMP_FORCE` と `Engine` を含む実際のフォルダーを指定します。リポジトリはゲームの外に置きます。パスは `.local/config.json` のみに保存され、再指定すると更新されます。

[repak 0.2.3](https://github.com/trumank/repak/releases/tag/v0.2.3) と [UAssetGUI 1.1.0](https://github.com/atenfyr/UAssetGUI/releases/tag/v1.1.0) を `.local/tools/` に置き、[toolchain.py](../jfcp/toolchain.py) に固定した SHA-256 で配布物と実行ファイルを検証します。再実行時には検証済みファイルを再利用します。システムへのインストールや PATH の変更は不要です。更新時は上流のリリースとハッシュを確認し、テストを再実行します。

## 言語と対応環境

`--lang ja`、`--lang en`、`--lang zh-CN`、`--lang zh-TW` でツールの言語を選びます。[ゲームの表示言語](LANGUAGES.ja.md)は別設定です。操作前に Windows 11 x64 クライアントであることを確認します。Windows 10、Windows Server などでは実行できません。CI は個別の部品と環境チェックのみを検証します。文書と記録ページは単独で読めます。

## コマンド

各コマンドに `python -m jfcp` を付けて実行します。[起動ガイド](MENU.ja.md)を先に確認してください。`offline play --start offline --guard` はオフライン検証専用です。

| コマンド | 処理 |
| --- | --- |
| `setup [--game PATH]` | Steam の構成を確認し、ツールを導入して模擬パッケージを作成し、パスを保存します。 |
| `doctor` | ツールのハッシュ、ビルド、V4 形式の 6 ファイルの末尾、空でない署名ファイルの有無を確認します。追加 PAK や既知の代替ランチャーも報告します。署名の検証は行いません。 |
| `tools` | ゲームデータを使わずにツールを導入、修復します。 |
| `smoke` | 模擬データで V4 パッケージを作成し、読み戻します。 |
| `survey [--exports]` | Content または `.local/exports/` の個別ファイルを調べ、`.local/reports/` に記録します。 |
| `probe [--all]` | 1 件または全メディアのコピーを書き出して再構成し、SHA-256 を比較します。 |
| `snapshot [name]` | ゲーム内の全ファイルの相対パスと SHA-256 を `.local/snapshots/` に保存します。既定名は `initial` で、上書きはしません。 |
| `verify [name]` | 全ハッシュを再計算し、追加、削除、変更、ビルドの違いがあれば非ゼロで終了します。 |
| `pack NAME` | `.local/stage/NAME` 内の用意したデータをパッケージ化し、内容を検証します。 |
| `text audit` / `text status` | メニューと字幕のリソースを検証するか、言語の設定を表示します。 |
| `text preview LANG` / `text set LANG` / `text restore` | 表示言語のプレビュー、設定、復元を行います。変更と復元の前にゲームを終了します。 |
| `gbc inspect` | 対象の共通戦闘データと 2 つのガードブレイク経路を確認します。 |
| `gbc actors` / `gbc charge` | 個別フローと隣接する攻撃判定を検査します。 |
| `menu play` / `menu backup` | ランチャーを開くか直近のセーブを保存します。 |
| `offline build` / `offline play` | オフライン候補を作成するか一時セッションを開始します。対戦の実験は両方とも初期状態で無効です。 |
| `offline pair --start gbc-lab` / `offline pair --start asta-lab` | 2 組のパッケージを確認し、インストールせずに空の[練習記録表](MENU.ja.md#practice)を作ります。対戦は同じ起動先で `offline play` を使い、B のみそれぞれ `--guard` または `--tracking` を加えます。 |
| `battle check` / `battle report` | シミュレーション 6 件またはローカル集計の再作成を実行します。 |
| `battle run` / `battle suite` | 単独または一括で自動対戦を試します。[ロックとロビーの条件](BATTLE.ja.md)を先に確認してください。 |
| `offline status` / `offline restore` | 状態確認またはゲーム終了後の復元を行います。 |
| `gbc build` / `gbc build --load-check` | 旧検証専用です。ガードフロー単体では通常の最大溜めまで無効になります。 |
| `gbc remove` / `menu remove` | 記録と一致する旧版のみを削除します。 |

スナップショットの作成や比較はゲームを閉じ、Steam の更新後に行います。現在の MOD も記録に含まれます。ファイルの復元はできないので別途バックアップを取ってください。更新後に新しい基準が必要なら `snapshot after-update` を使えます。

## 検証範囲

参照環境の Steam アプリ ID は `816020`、ビルドは `8523149` で、UE 4.19 の識別文字列があります。V4 形式の 6 パッケージはインデックスが暗号化されています。形式だけではゲーム内の読み込みを証明できません。ゲームファイル、鍵、改変したプログラム、外部ツールの配布は行いません。

Movies 以下の単独の `.uasset` 191 件を検証しました。UAssetGUI 1.1.0 では長さゼロのテキスト表が `null` となり、再構成した結果に差が出ました。直接の読み戻しに失敗し、かつ `GatherableTextData` が `null` の場合だけ空配列 `[]` で再試行します。191 件すべてで元のハッシュに一致しました。[UAssetAPI の読み書き](https://github.com/atenfyr/UAssetAPI/blob/v1.1.0/UAssetAPI/UAsset.cs)と[検証コード](../jfcp/toolchain.py)を参照してください。

[GBC 候補](GBC.ja.md) はガード動作、最大溜め、対になる攻撃行を検証し、メディア編集機能は使いません。テスト後は全 3,474 ファイルが手元のスナップショットと一致しました。

## 動画と戦闘データの区別

`survey` の結果は MP4 参照 187 件、メディアプレーヤー 3 件、メディアテクスチャ 1 件のマーカーでした。`Movies/SkillAsset` の 170 件はすべて MP4 を参照しており、単独の `.uexp` はありませんでした。このコマンドは PAK の中を読みません。

使用権のある個別データは関連ファイルをそろえて `.local/exports/` に置き、`python -m jfcp survey --exports` を実行します。`.local/reports/exports.json` に出力されるのは相対パス、対応する `.uasset` の有無、形式の手がかりだけです。

[Olganix の jumpforceTool](https://github.com/Olganix/jumpforceTool) が扱う `BNDFLL` 付きの `.uexp` や `.prm`、`.prmdef`、`.frmd`、`.asb`、`.apb` の識別文字列を探します。偶然一致することもあるため、用途は挙動の比較で確かめてください。

## 実験用パッケージ

小文字、数字、ハイフン、下線で実験名を決め、自作のクック済みファイルを次のように分けます。

```text
.local/stage/gbc-01/JUMP_FORCE/Content/Example/
    Test.uasset
    Test.uexp
```

`python -m jfcp pack gbc-01` を実行します。単独の `.uasset` は利用できます。`.uexp` と `.ubulk` には同名の主ファイルが必要です。必要な関連ファイルをそろえてください。すべての依存関係や内容の妥当性までは判断できません。無関係なファイル、空ファイル、リンクは拒否します。

汎用の `pack` は `.local/builds/` にマウント先 `../../../` の V4 パッケージとハッシュ一覧を作成します。セッションには検証済みのローカルデータと確認済みの規則のみを使い、外部ファイルのパスは受け付けません。

## 開発者向けテスト

```powershell
python -m unittest discover -s tests -v
node --check playtest/app.js
node --check menu/app.js
node feedback/render.cjs --check
node --test tests/playtest.test.js tests/feedback.test.js tests/menu.test.js tests/timing.test.js
python -m unittest discover -s tests -p steam_check.py -v
```

テスト環境で先に `python -m pip install -r requirements-menu.txt` を実行します。CI は模擬データのみを使います。Web テストには Node.js 22 以降が必要です。Windows 11 x64 では `python -m jfcp tools` でパッケージツールを設定します。最後のコマンドは任意です。Steam のデータを読み取り、アバターの一覧と Lua の遷移を照合した後、一時フォルダーだけでパッケージを作成、導入、削除します。Steam やゲームは起動しません。

書き出したデータ、録画、Steam マニフェスト、設定のバックアップ、生成した PAK は Git に含めないでください。公開前に `git diff --cached --stat` を確認し、必要な観察結果と時刻だけを共有します。プルリクエストに AI の担当内容を記載してください。
