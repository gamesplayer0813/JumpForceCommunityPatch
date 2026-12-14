# Jump Force コミュニティパッチ

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[起動メニュー](docs/MENU.ja.md) · [プレイヤーの声](feedback/README.ja.md) · [ロードマップ](docs/ROADMAP.ja.md) · [開発環境](docs/DEVELOPMENT.ja.md) · [言語設定](docs/LANGUAGES.ja.md) · [不具合を報告](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat-ja.yml)

> **Windows 11 x64 の Steam 版専用です。事前にゲームを所有し、インストールしておく必要があります。**
>
> ゲーム本体、ゲームファイル、DLC、DLC キャラクターの解放ツールは提供しません。DLC の利用にはご自身の Steam アカウントで該当するコンテンツを所有している必要があります。

『JUMP FORCE』で再現できる対戦上の不具合を直す非公式プロジェクトです。まずガード硬直中のガードブレイク（GBC）に取り組みます。既知の不具合を解消し、回帰テストに合格した後で新キャラクターを検討します。

[gamesplayer0813](https://github.com/gamesplayer0813) が方針と優先順位を決め、ゲームプレイに関する判断を行います。**現在の開発担当は OpenAI Codex** で、ツール、テスト、文書を作成しています。今後ほかの AI が参加する可能性もあります。

> **Steam 3.02 · ビルド `8523149`**。別のランチャーが既にある環境で Steam から起動し、一時パッケージの反映を確認しました。標準ランチャーのみの環境は未確認です。後片付けが済むまでコンソールを開いたままにし、生成した PAK を手動で配置しないでください。

## 起動メニューとアバターの記録

[セットアップ](docs/MENU.ja.md)後に [Launch-JFCP.cmd](Launch-JFCP.cmd) を開き、「オフライン対戦」で GBC 実験を選んで起動します。アバター選択後、物語の進行条件を満たせば受付が自動で開きます。「クイックメニュー」ではゲーム内メニューを先に表示します。オンライン対戦は一時パッチを使わず Steam から起動します。

クイックメニューの表示中はロビーを隠します。3D マップ自体は読み込まれます。任務、ショップ、強化、J スキル鑑賞はゲーム本来の画面を使います。ランチャーではアバターごとに技と外見を個別またはセットで保存・選択できます。プレイ中のアバター変更や自動装備は未対応です。

[オープニングの短縮](docs/MENU.ja.md) · `python -m jfcp intro status` · `python -m jfcp intro restore`

「オフライン対戦」の確認画面で「オフラインモード」を選ぶと、GBC は 3 対 1 で交代とサポートを、アスタは 1 対 1 で追尾を比較できます。A と B は別々に起動します。「A/B 記録表を作成」はゲームを起動せず両方のパッケージを確認し、空の記録表を作ります。[練習手順](docs/MENU.ja.md#practice)。新しい対戦条件の実機確認はこれからです。

[GBC 自動テスト](docs/BATTLE.ja.md) · [Check-GBC.cmd](Check-GBC.cmd) でゲームを起動せずに 6 件のシミュレーションを実行できます。[Arm-GBC.cmd](Arm-GBC.cmd) はオフラインロビーに入ってから Windows をロックする実機用です。ロック中の起動から対戦完了までは未確認です。

## 優先する修正

1. **GBC**。直前の攻撃によるガード硬直中は、交代やサポートの有無を問わずガードを崩せないようにします。行動可能になった瞬間から通常のため攻撃によるガードブレイクは有効にします。
2. **アスタのブラックメテオライト**。密着時、壁際、高低差が小さい場面の空振りを調べます。本来の射程と正当な回避を維持します。
3. **その他の対戦不具合**。一件ずつ原因を切り分け、再現手順と修正前後の結果を残します。

## 言語

ツールとオフライン記録ページで日本語、英語、簡体字中国語、繁体字中国語を選べます。記録ページの右上で切り替えるか、ツールで `python -m jfcp --lang ja doctor` を実行してください。ほかの言語は `en`、`zh-CN`、`zh-TW` です。

Steam で英語、簡体字、繁体字を選べます。日本語のメニューと字幕を試すには、Steam で本作を **English** に設定し、起動確認画面で「日本語」を選択します。日本語表示を実機で確認済みですが、一部に英語が残り、物語の字幕は全編未検証です。音声は変更しません。[言語設定](docs/LANGUAGES.ja.md)。

## テストへの参加

まず[優先度順の報告と要望](feedback/README.ja.md)で出典、現状の見立て、次の確認事項をご覧ください。手元で [feedback/index.html](feedback/index.html) を開けば、絞り込み、並べ替え、判断の保存ができます。掲載は採用を意味しません。

リポジトリをダウンロードし、同じフォルダーのファイルをそろえたまま [playtest/index.html](playtest/index.html) をブラウザーで開きます。

- ビルド、チーム、ステージ、FPS、既存 MOD を記入します。基準版を A、別に試す候補版を B に記録します。
- `GBC-06` の通常のため攻撃から始め、`GBC-01` の交代連係を試します。`GBC-04` と `GBC-05` で硬直の最終フレームと行動可能な最初のフレームを比較します。
- アスタは `AST-07` の平地の対照例から始めます。間合いや向きが違う場合は記録を分けてください。
- タイミングが曖昧な場合は「不明」を選びます。JSON で保存、再開できます。Markdown レポートは共有前に個人情報がないか確認してください。

## 開発環境

Windows 11 x64、Python 3.11 以降、メディア検証には .NET Desktop Runtime 8 x64 が必要です。リポジトリのルートで実行します。

```powershell
python -m pip install -r requirements-menu.txt
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
python -m jfcp gbc inspect
python -m jfcp gbc charge
python -m jfcp offline build --guard
```

自動検出に失敗した場合は `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` の例に従い、実際のパスを指定してください。スナップショットはファイルのハッシュを記録します。バックアップは別に用意してください。

`python -m jfcp gbc charge` で溜め攻撃を検査し、`python -m jfcp offline build --guard` でローカル用に作成します。プレイは `python -m jfcp offline play --start offline --guard` を使います。[GBC の検証記録](docs/GBC.ja.md)。

**固定条件の対戦で動作を確認しました。** ガード中の CPU に単発の最大溜めは有効、初撃ガード直後の最大溜めは無効、間を置くと再び有効でした。タイミングはスクリプトで固定しています。交代、援護、硬直明け最初のフレームは要検証です。GBC 検証中はアスタの追尾を無効にしてください。生成物は配布しないでください。

## ライセンスとクレジット

本プロジェクトの独自の成果は商用、改変、再配布、非公開ソースの製品にも利用できます。共有時はクレジット、説明ページ、README のいずれかに **gamesplayer0813** と明記してください。

> Jump Force Community Patch by gamesplayer0813

個人利用での公開クレジットや AI への別途の表記は不要です。[ライセンス原文](LICENSE)をご覧ください。ゲーム素材、商標、外部ツールの権利は各権利者に帰属します。本プロジェクトはゲームの開発元や販売元とは無関係です。

[ライセンス参考訳](docs/LICENSE.ja.md)
