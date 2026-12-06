# Dishka 導入計画

- **起票日** 2026-12-05
- **ステータス** 実装・検証完了、PR レビュー待ち
- **対象ブランチ** `codex/introduce-dishka`
- **対象 PR** [#45](https://github.com/tMorriss/HomeIotManager/pull/45)
- **システム仕様書** [docs/architecture.md](../architecture.md)

## 背景

Web と常駐 Worker がそれぞれ設定、DB コネクター、HTTP クライアント、`HomeService` を組み立てていた。共通の依存関係を Dishka の Provider に集約する。

## 設計

- `homeiot/di.py` の `HomeIotProvider` に依存関係を `Scope.APP` で登録し、同じ起動処理の中で設定と DB コネクターを共有する。
- CLI の Uvicorn 用ファクトリと Worker 起動処理で必要な型を解決し、`create_app()` と `BatchWorker` に必須引数として渡す。Web では SwitchBot Webhook クライアントを、Worker では SwitchBot API クライアントを使用する。
- テストでは `create_app()` と `BatchWorker` に依存先を直接渡す。DB と HTTP の接続は Web の lifespan と Worker の停止処理で解放する。
- 依存ライブラリの追加、起動処理の変更、テストと設計文書の更新を 1 件の PR で扱う。

## 作業チェックリスト

- [x] Dishka を実行時依存に追加し、共通 Provider を実装
- [x] Web と Worker の起動処理を共通 Provider に接続
- [x] Web と Worker のテストで設定と DB コネクターの共有を検証
- [x] アーキテクチャ仕様と作業履歴を更新
- [x] Python 3.15 でリントと単体テストを実行し、PR #45 を作成
- [ ] PR をレビューしてマージ

## 検証結果

Python 3.15.2 で `tox -e lint,unittest` が成功した。単体テストは 113 件すべて成功し、カバレッジは 100% だった。
