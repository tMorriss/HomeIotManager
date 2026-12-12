# HomeIotManager

HomeIotManager は、在宅・外出の自動判定、スマート家電（Philips Hue、ルンバ）の自動制御、および入退室ログの記録を行う常駐型 IoT 連携システムです。

---

## 1. ディレクトリ構造

```
HomeIotManager/
├── .github/
│   ├── actions/
│   │   └── setup-python-env/    # GitHub Actions 共通セットアップアクション
│   └── workflows/
│       └── ci.yml               # GitHub Actions CI 設定
├── homeiot/                     # メインアプリケーションパッケージ
│   ├── config.py                # 環境変数設定ローダー
│   ├── constants.py             # 動作パラメータ定数
│   └── db/                      # DB アクセス層
├── scripts/                     # 開発・運用サポートスクリプト
│   └── check_filenames.py       # スネークケースファイル名チェック
├── tests/                       # 単体テスト
├── e2e/                         # HTTP 経由の E2E テスト
├── docs/                        # ドキュメント (architecture.md, work_history.md, plans/)
├── AGENTS.md                    # エージェント & 開発者向けガイド
├── .flake8                      # Flake8 設定
├── pyproject.toml               # 依存関係とカバレッジ設定
├── tox.ini                      # lint・単体テスト・E2E の実行設定
├── uv.lock                      # 解決済みの依存関係
├── .env.example                 # 環境変数サンプル
└── README.md                    # 本ドキュメント
```

---

## 2. 開発・テスト手順

### セットアップ

[uv](https://docs.astral.sh/uv/getting-started/installation/) をインストールし、リポジトリのルートで実行してください。uv は Python 3.15 の仮想環境を作成し、`uv.lock` に従ってアプリケーションと tox を同期します。各 tox 環境の依存関係も tox-uv が同じロックファイルから同期します。

```bash
uv sync --locked
```

依存関係を変更するときは `uv add` または `uv remove` を使い、`pyproject.toml` と `uv.lock` を一緒に更新してください。開発用の追加には `uv add --group lint` または `uv add --group test` を使います。

### lint・単体テスト・E2E の実行

ローカルと GitHub Actions で同じコマンドを実行します。

```bash
uv run --locked tox -e lint
uv run --locked tox -e unittest
uv run --locked tox -e e2e
```

一括実行は `uv run --locked tox` です。単体テストはカバレッジ 100% を合格条件とし、`htmlcov/index.html` と `coverage.xml` を出力します。E2E はダミー設定で Uvicorn を起動し、ループバック上の HTTP 経由で SwitchBot Webhook を検証します。

[![codecov](https://codecov.io/gh/tMorriss/HomeIotManager/graph/badge.svg?token=1DVQGPKAX9)](https://codecov.io/gh/tMorriss/HomeIotManager)

---

## 3. デプロイ

HomeIotManager は Podman Quadlet とユーザー systemd サービスで動作します。Jenkins ジョブは、Podman を運用する Linux ユーザー自身として `build/jenkins.sh` を実行してください。スクリプトは実行ユーザーの rootless Podman と `$HOME/.config/containers/systemd/homeiot/` を使って Quadlet ユニットを配置し、`homeiot-pod.service` と各コンテナを起動します。Web と Worker は `homeiot-pod` 内の別コンテナとして起動し、ホストのポート `8082` を Web コンテナ内のポート `8080` に転送します。

設定値は Podman Secrets として管理され、Quadlet 経由で各コンテナの環境変数に渡されます。ホスト再起動後の自動起動には、管理者が実行ユーザーの linger を事前に有効にしておく必要があります（デプロイスクリプトでは変更しません）。Jenkins に以下の環境変数を登録してください。

- `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASS`, `DB_NAME`: MySQL 接続情報
- `TARGET_PHONE_IPS`: 在宅判定対象のスマートフォン IP アドレス（カンマ区切り）
- `HUE_BRIDGE_IP`, `HUE_BRIDGE_ID`, `HUE_APPLICATION_KEY`: Philips Hue 接続情報
- `HUE_ON_GROUPED_LIGHT_RESOURCE_ID`, `HUE_OFF_GROUPED_LIGHT_RESOURCE_ID`, `HUE_ON_SCENE_RESOURCE_ID`: Hue v2 のリソース ID
- `IFTTT_WEBHOOK_KEY`: IFTTT Webhook キー
- `SWITCHBOT_WEBHOOK_TOKEN`: SwitchBot Webhook 検証トークン
- `SWITCHBOT_API_TOKEN`, `SWITCHBOT_API_SECRET`: SwitchBot OpenAPI 認証情報
- `PRESENCE_SENSOR_DEVICE_ID`: 死活監視対象の Presence Sensor の device ID

### サービスの操作

Jenkins ジョブを実行する Linux ユーザーで操作します。

```bash
systemctl --user status homeiot-pod.service
systemctl --user restart homeiot-pod.service
systemctl --user stop homeiot-pod.service
journalctl --user -u homeiot-pod.service
journalctl --user -u homeiot-web.service
journalctl --user -u homeiot-worker.service
```

## 4. ドキュメント

- [システム仕様書 (docs/architecture.md)](docs/architecture.md)
- [開発・運用ガイド (AGENTS.md)](AGENTS.md)
- [作業履歴一覧 (docs/work_history.md)](docs/work_history.md)
