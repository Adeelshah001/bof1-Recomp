> [!NOTE]
> **AI 利用について:** 本プロジェクトの開発には AI を活用しています。

<p align="center">
  <img src="breath_of_fire_recomp_logo.png" alt="Breath of Fire Recomp" width="700">
</p>
<p align="center"><a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <strong>日本語</strong></p>
<p align="center">ゲームボーイアドバンス版『ブレス オブ ファイア 竜の戦士』を Windows・Linux・macOS 向けに再コンパイルする非公式プロジェクトです。</p>
<p align="center"><a href="https://github.com/Adeelshah001/bof1-Recomp/releases/latest"><strong>最新版をダウンロード</strong></a></p>
<p align="center"><a href="https://adeelshah001.github.io/bof1-Recomp/dashboard/"><strong>開発ダッシュボード</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="Ko-fi%20banner.png" alt="Ko-fi で支援する" width="300"></a></p>

## 機能

- **Omni ランチャー：** 対応する北米版・欧州版・日本版の未改変 GBA ROM を選択できます。初回起動時にゲームを準備し、コンパイルします。
- **Recomp メニュー：** **F1** キーまたはコントローラーの左トリガーで開きます。一時停止、設定変更、アップデートの確認、確認画面を経てのゲーム終了ができます。
- **画面表示：** 北米版のワイド画面、フルスクリーン、自動または 1×～10× のウィンドウ拡大率に対応。スキャンラインとバイリニアフィルターも選べます。スキャンラインは出力倍率 2× 以上で表示されます。
- **操作設定：** キーボードとコントローラーの割り当てを変更できます。各操作に最大 2 つの入力を設定でき、必要に応じて 1 つの入力を複数の操作に割り当てられます。操作設定画面のボタン表記は、使用中の入力機器に合わせて変わります。
- **早送り：** オフ → 2× → 4× を切り替えられます。早送り中もゲーム音は消えません。
- **ゲーム内セーブの保持：** 原作でセーブできる場面で保存できます。続きを始めても、そのセーブデータは消えません。
- **Breath of Fire Improved 2.2：** ThegreatBen による北米版向けパッチを同梱。欧州版と日本版には検証済みの変更の一部が適用されますが、どちらもプレビュー版です。

## ゲーム内の対応言語

- **北米版 ROM：** 英語。
- **欧州版 ROM：** 英語・フランス語・ドイツ語。セーブデータは 3 言語で共通です。
- **日本版 ROM：** 日本語。

言語を変更するとゲームが再起動するため、先にセーブしてください。別の地域版に切り替えるには対応する ROM が必要で、セーブデータも地域ごとに分かれます。

## 動作環境と起動方法

1. Windows x64、Linux x86-64、macOS（Apple Silicon または Intel）用の ZIP をダウンロードします。
2. ZIP 全体を書き込み可能なフォルダーに展開します。未改変の ROM を `game/` に入れるか、起動時に選択します。
3. Windows または Linux では `BOF1R.exe`、macOS では `BOF1R.command` を開きます。初回起動時にゲームがコンパイルされます。

OS ごとの必要なツールと更新方法は、[セットアップガイド（英語）](docs/player-setup.txt) を参照してください。Windows の新規セットアップで Git が見つからない場合は、Git for Windows をインストールし、PATH から実行できるようにしてください。オープンソースの BIOS を同梱していますが、任天堂の BIOS やゲーム ROM は含まれていません。

## ソースコードと協力

本プロジェクトでは [GBARecomp](https://github.com/mstan/gbarecomp) と SDL2 を使用しています。[Windows 用ビルドスクリプト](start_bof1r_recomp.ps1) を参照するか、不具合や提案を [GitHub Issues](https://github.com/Adeelshah001/bof1-Recomp/issues) にお寄せください。ゲームファイルやセーブデータはリポジトリにアップロードしないでください。

本プロジェクトは非公式のファンプロジェクトです。原作および原作の素材に関する権利は、それぞれの権利者に帰属します。
