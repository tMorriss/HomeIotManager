# HomeIotManager 作業履歴 (Work History)

本ドキュメントは、HomeIotManager における改修案件・計画の履歴を記録するドキュメントです。

- **開発規約・計画書管理方針**: [../AGENTS.md](../AGENTS.md)
- **システム仕様書 (正式版)**: [architecture.md](architecture.md)
- **個別計画書一覧**: [plans/](plans/)

---

## 案件履歴一覧

| 計画日 | 案件名 | ステータス | 計画書 | 主な内容 |
|---|---|---|---|---|
| 2026-09-20 | in_out_log からの移行・再構築 | **中断 (Aborted)** | [plans/2026-09-20-migration-from-in-out-log.md](plans/2026-09-20-migration-from-in-out-log.md) | 現行 in_out_log の完全リプレイス。Podman Pod 化（Web: 8930, Worker: 10秒間隔）、パブリックリポジトリセキュリティ、MoneyBook 準拠 CI/CD。PR 1〜7 に細かく分割して実装。（PR 5 完了時点で非同期処理化計画へ移行） |
| 2026-09-21 | バッチ処理・Webサーバーの非同期処理化 (asyncio対応) | **完了 (Completed)** | [plans/2026-09-21-async-execution-plan.md](plans/2026-09-21-async-execution-plan.md) | Web サーバーおよび常駐バッチワーカー全般の `asyncio` 非同期化。`httpx`, `aiomysql`/`asyncmy`, ASGI 対応等によるリアルタイム性・レスポンス性能向上。PR Async 1〜6 に分割して実装。 |
| 2026-11-03 | Podman Quadlet への移行 | **完了 (Completed)** | [plans/2026-11-03-podman-quadlet-migration.md](plans/2026-11-03-podman-quadlet-migration.md) | PR #21をmainへマージ。`podman play kube` からQuadletへ移行し、Jenkins実行ユーザーのrootless Podman / systemdを使用、設定をPodman Secretsで注入。 |
| 2026-11-03 | in_out_log とのロジック差分修正 | **実装完了 (Implementation Completed)** | [plans/2026-11-03-restore-legacy-business-logic.md](plans/2026-11-03-restore-legacy-business-logic.md) | 移行後に生じた在宅・外出判定、ログ、Webhook、Hue・IFTTTの意図しない差分を、非同期構成を維持して修正。全78件とlint成功。tox unittestはWindows環境の`aiomysql`/`pwd`読み込み問題により実行不可。 |
| 2026-11-07 | Webhook 公開ポートを8082へ変更 | **実装中 (Implementation in Progress)** | [plans/2026-11-07-change-webhook-port-to-8082.md](plans/2026-11-07-change-webhook-port-to-8082.md) | Quadlet のホスト公開ポートと README・アーキテクチャ仕様を `8930` から `8082` に変更。デプロイ環境の Nginx 更新と疎通確認が残る。 |
| 2026-11-08 | SwitchBot 人感センサー Pro の Webhook 対応 | **実装中 (Implementation in Progress)** | [plans/2026-11-08-switchbot-presence-sensor-pro-webhook.md](plans/2026-11-08-switchbot-presence-sensor-pro-webhook.md) | Webhook をデバイス別に振り分け、Pro の `DETECTED` / `NOT_DETECTED` を `presence_sensor` テーブルへ保存。 |
| 2026-11-08 | Web エンドポイント整理 | **実装完了 (Implementation Completed)** | [plans/2026-11-08-web-endpoint-cleanup.md](plans/2026-11-08-web-endpoint-cleanup.md) | FastAPI 自動生成ドキュメントと未使用の /healthz を削除し、Web コンテナ内ポートを 8080 に統一。 |
| 2026-11-08 | 在室確認への Presence Sensor 状態反映 | **実装完了 (Implementation Completed)** | [plans/2026-11-08-use-presence-sensor-for-presence-check.md](plans/2026-11-08-use-presence-sensor-for-presence-check.md) | `presence_sensor` の最新値が `DETECTED` の場合、スマートフォン Ping 応答なしでも在宅として判定。 |
| 2026-11-08 | 在室・外出判定のしきい値を60秒に統一 | **実装完了 (Implementation Completed)** | [plans/2026-11-08-shorten-departure-threshold-to-60-seconds.md](plans/2026-11-08-shorten-departure-threshold-to-60-seconds.md) | Presence Sensor Pro による補助を踏まえ、在室・外出の確定しきい値を60秒に統一。 |
| 2026-11-10 | 在室・外出判定のしきい値を180秒に変更 | **実装完了 (Implementation Completed)** | [plans/2026-11-10-set-presence-threshold-to-180-seconds.md](plans/2026-11-10-set-presence-threshold-to-180-seconds.md) | 外出・帰宅判定の共通しきい値を3分（180秒）に変更。 |
| 2026-11-15 | Presence Sensor の死活監視 | **実装中 (Implementation in Progress)** | [plans/2026-11-15-presence-sensor-health-check.md](plans/2026-11-15-presence-sensor-health-check.md) | SwitchBot OpenAPI の状態と `lasts` の active/inactive 時刻を使い、停止中のセンサー状態を在室判定から除外。 |
| 2026-11-22 | Hue API v2 への移行 | **実装完了 (Implementation Completed)** | [plans/2026-11-22-migrate-hue-api-v2.md](plans/2026-11-22-migrate-hue-api-v2.md) | HTTPS /clip/v2、application key ヘッダー、ブリッジ ID による TLS 検証と固定 IP 接続、v2 リソース ID の環境変数化。 |
| 2026-11-30 | IFTTT シーリングライト制御の削除 | **実装完了 (Implementation Completed)** | [plans/2026-11-30-remove-ceiling-light-ifttt.md](plans/2026-11-30-remove-ceiling-light-ifttt.md) | 不要になった照明用 IFTTT 制御を削除し、Hue とルンバの制御を維持。 |
| 2026-12-05 | Dishka による依存性注入の導入 | **実装完了 (Implementation Completed)** | [plans/2026-12-05-introduce-dishka.md](plans/2026-12-05-introduce-dishka.md) | Web と Worker の依存関係の組み立てを共通化。PR #45 でレビュー待ち。 |
| 2026-12-06 | 帰宅時の照度に応じた自動点灯 | **実装完了 (Implementation Completed)** | [plans/2026-12-06-arrival-light-level.md](plans/2026-12-06-arrival-light-level.md) | 人感センサ Pro の照度レベルが4以下の場合に帰宅時の照明を点灯。 |
| 2026-12-08 | 依存関係の uv 移行と tox による検証 | **実装完了 (Implementation Completed)** | [plans/2026-12-08-migrate-to-uv.md](plans/2026-12-08-migrate-to-uv.md) | 依存関係を uv で管理し、ローカルと CI で lint・単体テスト を同じ tox コマンドで実行。 |
| 2026-12-13 | uv.lock の定期更新 | **実装完了 (Implementation Completed)** | [plans/2026-12-13-update-uv-lock.md](plans/2026-12-13-update-uv-lock.md) | GitHub Actions で `uv.lock` の差分を更新 PR として提出する。 |
