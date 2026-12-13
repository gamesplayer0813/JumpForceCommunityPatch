# Jump Force コミュニティパッチ

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[起動メニュー](docs/MENU.ja.md) · [プレイヤーの声](feedback/README.ja.md) · [ロードマップ](docs/ROADMAP.ja.md) · [開発環境](docs/DEVELOPMENT.ja.md) · [言語設定](docs/LANGUAGES.ja.md) · [不具合を報告](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat-ja.yml)

> **Windows 11 x64 の Steam 版専用です。事前にゲームを所有し、インストールしておく必要があります。**
>
> ゲーム本体、ゲームファイル、DLC、DLC キャラクターの解放ツールは提供しません。DLC の利用にはご自身の Steam アカウントで該当するコンテンツを所有している必要があります。

『JUMP FORCE』で再現できる対戦上の不具合を直す非公式プロジェクトです。まずガード硬直中のガードブレイク（GBC）に取り組みます。既知の不具合を解消し、回帰テストに合格した後で新キャラクターを検討します。

[gamesplayer0813](https://github.com/gamesplayer0813) が方針と優先順位を決め、ゲームプレイに関する判断を行います。**現在の開発担当は OpenAI Codex** で、ツール、テスト、文書を作成しています。今後ほかの AI が参加する可能性もあります。

> **Steam 3.02 の実機結果**。未署名のメニュー PAK で Lua の実行前にゲームが終了しました。個別ファイルの試験でも従来の選択画面と 3D ロビーが表示されました。GBC と姿勢テストを含め未署名パッケージの導入を停止しています。生成した PAK を手作業でゲームに入れないでください。旧版を導入した場合は終了後に該当する `python -m jfcp menu remove` または `python -m jfcp gbc remove` を実行してください。

## 起動メニューとアバターの記録

[設定](docs/MENU.ja.md)後に [Launch-JFCP.cmd](Launch-JFCP.cmd) を開くと、モード案内、セーブのバックアップ、アバター別の技と外見の記録が使えます。Steam で通常起動した後、ゲーム内でアバターを選び、受付へ向かいます。ゲーム内の直接切り替え、装備の自動適用、GBC 修正は未対応です。

技と外見を組み合わせ、手元のプロフィールで一括切り替えができます。「テキスト比較」ではインストール済みのメニューや字幕を日本語を含む 4 言語で確認できます。

[オープニングの短縮](docs/MENU.ja.md) · `python -m jfcp intro status` · `python -m jfcp intro restore`

## 優先する修正

1. **GBC**。直前の攻撃によるガード硬直中は、交代やサポートの有無を問わずガードを崩せないようにします。行動可能になった瞬間から通常のため攻撃によるガードブレイクは有効にします。
2. **アスタのブラックメテオライト**。密着時、壁際、高低差が小さい場面の空振りを調べます。本来の射程と正当な回避を維持します。
3. **その他の対戦不具合**。一件ずつ原因を切り分け、再現手順と修正前後の結果を残します。

## 言語

ツールとオフライン記録ページで日本語、英語、簡体字中国語、繁体字中国語を選べます。記録ページの右上で切り替えるか、ツールで `python -m jfcp --lang ja doctor` を実行してください。ほかの言語は `en`、`zh-CN`、`zh-TW` です。

ゲームを終了して **Steam ライブラリ → JUMP FORCE → プロパティ → 一般 → 言語** から変更します。Steam 3.02 のタイトルで英語、簡体字、繁体字を確認しました。日本語は表示言語の一覧にありません。[実機結果と制限](docs/LANGUAGES.ja.md)。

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

生成物は `.local/` に保存します。ゲームデータを含む PAK を配布しないでください。旧版の削除は `gbc remove` を使います。操作の前に[テスト手順](docs/GBC.ja.md)を確認してください。元ファイル、アンチチート、DLC の権利には変更を加えません。

## ライセンスとクレジット

本プロジェクトの独自の成果は商用、改変、再配布、非公開ソースの製品にも利用できます。共有時はクレジット、説明ページ、README のいずれかに **gamesplayer0813** と明記してください。

> Jump Force Community Patch by gamesplayer0813

個人利用での公開クレジットや AI への別途の表記は不要です。[ライセンス原文](LICENSE)をご覧ください。ゲーム素材、商標、外部ツールの権利は各権利者に帰属します。本プロジェクトはゲームの開発元や販売元とは無関係です。

[ライセンス参考訳](docs/LICENSE.ja.md)
