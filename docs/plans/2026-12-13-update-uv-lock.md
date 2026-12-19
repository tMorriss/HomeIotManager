# uv.lock の定期更新

## 背景

[MoneyBook PR #260](https://github.com/tMorriss/MoneyBook/pull/260) と同じスケジュールで、依存関係の更新をレビューできるようにする。

## 設計と PR の範囲

GitHub Actions を毎週土曜 09:30（日本時間）に実行する。手動実行にも対応し、更新処理はデフォルトブランチでのみ行う。既存の共通アクションで Python と uv をセットアップし、`uv lock --upgrade` を実行する。`uv.lock` に差分があれば `automation/update-uv-lock` ブランチから更新 PR を作成または更新する。

`create-pull-request` の `reviewers` 入力で、更新 PR の作成または更新時に `tMorriss` にレビューを依頼する。メール通知の有無は GitHub アカウントの通知設定に従う。定期更新の導入とレビュー依頼の簡素化はそれぞれの PR にまとめる。

## 進捗と検証

- [x] ワークフローを追加し、開発ガイドとアーキテクチャを更新する。
- [x] `actionlint` で追加ワークフローを検証し、uv 経由で tox の lint と unittest を実行する。単体テスト 121 件が通過し、カバレッジは 100%。
- [ ] マージ後、デフォルトブランチで手動実行する。更新 PR が新規作成された場合は、変更対象が `uv.lock` のみで、`tMorriss` にレビューが依頼されていることを確認し、PR 上で CI の実行を承認する。
