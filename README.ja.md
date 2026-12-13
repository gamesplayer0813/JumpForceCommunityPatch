# Jump Force コミュニティパッチ

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[起動メニュー](docs/MENU.ja.md) · [プレイヤーの声](feedback/README.ja.md) · [ロードマップ](docs/ROADMAP.ja.md) · [開発環境](docs/DEVELOPMENT.ja.md) · [言語設定](docs/LANGUAGES.ja.md) · [不具合を報告](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat-ja.yml)

> **Windows 11 x64 の Steam 版専用です。事前にゲームを所有し、インストールしておく必要があります。**
>
> ゲーム本体、ゲームファイル、DLC、DLC キャラクターの解放ツールは提供しません。DLC の利用にはご自身の Steam アカウントで該当するコンテンツを所有している必要があります。

『JUMP FORCE』で再現できる対戦上の不具合を直す非公式プロジェクトです。まずガード硬直中のガードブレイク（GBC）に取り組みます。既知の不具合を解消し、回帰テストに合格した後で新キャラクターを検討します。

[gamesplayer0813](https://github.com/gamesplayer0813) が方針と優先順位を決め、ゲームプレイに関する判断を行います。**現在の開発担当は OpenAI Codex** で、ツール、テスト、文書を作成しています。今後ほかの AI が参加する可能性もあります。

> **フェーズ 1 · GBC 実験版**
>
> Steam ビルド `8523149` で共通のガードブレイク経路を特定しました。[ローカルでの作成とテスト手順](docs/GBC.ja.md)を用意し、パッケージの読み戻しと取り外しを確認済みです。実戦での効果と行動可能な最初のフレームは未検証です。正式版はまだありません。

## 起動メニューとアバターの記録

[セットアップ](docs/MENU.ja.md)後、[Launch-JFCP.cmd](Launch-JFCP.cmd) をダブルクリックします。オフライン、オンライン、物語、ミッション、ショップ、強化、J スキル鑑賞、元の編集操作を選べます。アバター別に技と外見を手元で保存して切り替えられます。現在もタイトルとロビー処理を読み込みます。ゲーム内の即時切り替えと装備の自動適用は未実装です。メニューと GBC は別々に検証してください。

## 優先する修正

1. **GBC**。直前の攻撃によるガード硬直中は、交代やサポートの有無を問わずガードを崩せないようにします。行動可能になった瞬間から通常のため攻撃によるガードブレイクは有効にします。
2. **アスタのブラックメテオライト**。密着時、壁際、高低差が小さい場面の空振りを調べます。本来の射程と正当な回避を維持します。
3. **その他の対戦不具合**。一件ずつ原因を切り分け、再現手順と修正前後の結果を残します。

## 言語

ツールとオフライン記録ページで日本語、英語、簡体字中国語、繁体字中国語を選べます。記録ページの右上で切り替えるか、ツールで `python -m jfcp --lang ja doctor` を実行してください。ほかの言語は `en`、`zh-CN`、`zh-TW` です。

ゲームのメニューと字幕は別の実験機能です。`python -m jfcp text audit` でローカルのテキスト表を確認し、`python -m jfcp text preview ja` で日本語の設定をプレビューします。ゲーム終了後に `python -m jfcp text set ja` で指定し、`python -m jfcp text restore` で戻せます。音声設定は変更しません。日本語のテキストは手元のファイルにありますが、Steam が日本語対応と表示しているのは音声のみです。[制限と確認手順](docs/LANGUAGES.ja.md)をご覧ください。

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
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
python -m jfcp gbc inspect
python -m jfcp gbc build
```

自動検出に失敗した場合は `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` の例に従い、実際のパスを指定してください。スナップショットはファイルのハッシュを記録します。バックアップは別に用意してください。

生成物は `.local/` に保存します。ゲームデータを含む PAK を配布しないでください。オフラインテストではゲームを終了してから `gbc install` または `gbc remove` を使います。操作の前に[テスト手順](docs/GBC.ja.md)を確認してください。元ファイル、アンチチート、DLC の権利には変更を加えません。

## ライセンスとクレジット

本プロジェクトの独自の成果は商用、改変、再配布、非公開ソースの製品にも利用できます。共有時はクレジット、説明ページ、README のいずれかに **gamesplayer0813** と明記してください。

> Jump Force Community Patch by gamesplayer0813

個人利用での公開クレジットや AI への別途の表記は不要です。[ライセンス原文](LICENSE)をご覧ください。ゲーム素材、商標、外部ツールの権利は各権利者に帰属します。本プロジェクトはゲームの開発元や販売元とは無関係です。

[ライセンス参考訳](docs/LICENSE.ja.md)
