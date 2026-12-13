# uv.lock の定期更新

## 背景

[MoneyBook PR #260](https://github.com/tMorriss/MoneyBook/pull/260) と同じスケジュールで、依存関係の更新をレビューできるようにする。

## 設計と PR の範囲

GitHub Actions を毎週土曜 09:30（日本時間）に実行する。手動実行にも対応し、更新処理はデフォルトブランチでのみ行う。既存の共通アクションで Python と uv をセットアップし、`uv lock --upgrade` を実行する。`uv.lock` に差分があれば `automation/update-uv-lock` ブランチから更新 PR を作成または更新する。

ワークフローと運用手順を 1 本の PR にまとめる。

## 進捗と検証

- [x] ワークフローを追加し、開発ガイドとアーキテクチャを更新する。
- [x] `actionlint` で追加ワークフローを検証し、uv 経由で tox の lint と unittest を実行する。単体テスト 121 件が通過し、カバレッジは 100%。
- [ ] マージ後、デフォルトブランチで手動実行する。差分がある場合は更新 PR の対象が `uv.lock` のみであることを確認し、PR 上で CI の実行を承認する。
