# 言語設定

[English](LANGUAGES.md) · [简体中文](LANGUAGES.zh-CN.md) · [繁體中文](LANGUAGES.zh-TW.md) · [日本語](LANGUAGES.ja.md)

[ホーム](../README.ja.md) · [開発環境](DEVELOPMENT.ja.md) · [対戦テスト記録](../playtest/index.html)

**パッチのコマンドには Windows 11 x64 と、所有・インストール済みの Steam 版 JUMP FORCE が必要です。** ツール、記録ページ、ゲームの表示言語は個別に選べます。

| 言語 | JFCP コード | ゲームの指定 | STXT タグ |
| --- | --- | --- | --- |
| 英語 | `en` | `en` | EN |
| 中国語（簡体字） | `zh-CN` | `zh-Hans` | CN |
| 中国語（繁体字） | `zh-TW` | `zh-Hant` | TW |
| 日本語 | `ja` | `ja` | JA |

## ツールと記録ページ

コマンドは Windows の表示言語に従い、対応しない場合は英語になります。`--lang` は環境変数 `JFCP_LANG` より優先されます。`auto` でシステムの言語に戻せます。例えば `python -m jfcp --lang ja text preview en` は、ゲームのテキストを英語にする設定を日本語でプレビューします。PowerShell では `$env:JFCP_LANG = "ja"` で現在のセッションの表示言語を日本語にできます。

記録ページは最初にブラウザーの設定を参照します。右上で言語を変更すると、ローカル保存が可能な環境ではその選択を記憶します。画面と Markdown レポートの言語が切り替わります。JSON 内の項目 ID、結果、入力したメモは変わりません。旧版の記録も読み込めます。

## ゲームのメニューと字幕

**次回の起動時に使う表示言語を指定する実験機能**です。実行中のゲームに新しいメニューを追加したり、音声を置き換えたりはしません。対象は Steam アプリ ID `816020`、ビルド `8523149` です。

1. `python -m jfcp text status` で Steam の言語設定とユーザー指定を確認します。この情報だけでは実際の表示言語は判定できません。
2. `python -m jfcp text audit` でローカルのテキスト表を検証します。`.local/reports/text-audit.json` に集計結果と言語コードを保存します。
3. `python -m jfcp text preview ja` で変更をプレビューします。`ja` は表のほかのコードに置き換えられます。
4. ゲームを終了し、`python -m jfcp text set ja` を実行してから Steam で起動してください。ツールはゲームを起動しません。
5. 再びゲームを終了して別の言語を選ぶか、`python -m jfcp text restore` で元に戻します。復元するまで `.local/game-text/restore.json` を保管し、共有しないでください。

対象は `%LOCALAPPDATA%\JUMP_FORCE\Saved\Config\WindowsNoEditor\GameUserSettings.ini` の `[Internationalization]` にある `Language` だけです。最初の変更時に元の設定を保存します。何度変更しても一度で元の言語に戻せます。あとから変更した他の設定は保持します。別のプログラムが言語を変えた場合は上書きしません。現在の設定とバックアップを確認してください。

`Culture`、`Locale`、音声設定、Steam の設定、セーブデータ、DLC、元のゲームパッケージには触れません。[Epic の UE4 言語設定の解説](https://dev.epicgames.com/documentation/en-us/unreal-engine/managing-the-active-culture-at-runtime?application_version=4.27)はエンジン全般の仕様です。ゲーム側の指定が優先される場合があります。

## データの照合結果と制限

各言語でシステム 112 表、ロビーとストーリー 303 表、キャラクターの台詞 94 表、体験版の台詞 6 表の計 515 表を確認しました。4 版の 40,544 個の ID は共通です。12,788 項目は全言語で空欄でした。空欄だけで翻訳の欠落とは判断できません。

| 版 | 文字あり | 他の版には文字がある空欄 | システムメニュー |
| --- | ---: | ---: | ---: |
| EN | 27,627 | 129 | 120/120 |
| CN | 27,574 | 182 | 120/120 |
| TW | 27,584 | 172 | 120/120 |
| JA | 27,728 | 28 | 120/120 |

各言語でシステムフォントの参照を 2 件ずつ確認しました。参照があってもすべての文字を表示できる保証はありません。

[Steam の対応言語一覧](https://help.steampowered.com/en/wizard/HelpWithGameTechnicalIssue?appid=816020)では英語と中国語の簡体字・繁体字が画面と字幕に対応し、日本語は音声のみです。日本語テキストはローカルにありますが、表示、フォント、Steam の設定との優先順位について実機確認が必要です。コンテンツの解放やゲームから取得したテキストの配布は行いません。

タイトル、システムメニュー、ロビーの会話、字幕を有効にした音声付きのシーン、対戦中の台詞を順に確認します。文字の欠け、はみ出し、別言語での表示、音声の変化を記録し、設定を戻して比較します。指定が反映されなければ [Steam のゲーム別の言語設定](https://help.steampowered.com/ja/faqs/view/4984-C127-121D-B3F2)で公式対応言語を選んでください。マニフェストやアカウント地域の変更は不要です。
