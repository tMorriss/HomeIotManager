'''HomeIotManager - CLI エントリーポイント モジュール

`python -m homeiot.cli` 経由で web（FastAPI サーバー）および worker（常駐バッチワーカー）の起動を行います。
'''

import argparse
import asyncio
import logging
import sys
from contextlib import closing
from typing import Optional, Sequence

import uvicorn
from fastapi import FastAPI

from homeiot import constants
from homeiot.app import create_app
from homeiot.clients.switchbot import SwitchBotApiClient
from homeiot.clients.switchbot_webhook import SwitchBotWebhookClient
from homeiot.config import Config
from homeiot.db.connector import DBConnector
from homeiot.di import make_homeiot_container
from homeiot.services.batch_worker import BatchWorker
from homeiot.services.home_service import HomeService


def create_web_app() -> FastAPI:
    '''Uvicorn の起動時に依存関係を解決し、Web アプリを作成します。'''
    with closing(make_homeiot_container()) as container:
        return create_app(
            config=container.get(Config),
            db_connector=container.get(DBConnector),
            switchbot_client=container.get(SwitchBotWebhookClient),
            home_service=container.get(HomeService),
        )


def main(argv: Optional[Sequence[str]] = None) -> None:
    '''CLI のメインエントリーポイント関数。'''
    parser = argparse.ArgumentParser(
        prog='homeiot',
        description='HomeIotManager CLI - web server or batch worker',
    )
    subparsers = parser.add_subparsers(dest='subcommand', required=True)

    # worker サブコマンド
    subparsers.add_parser('worker', help='Start resident batch worker')

    # web サブコマンド
    subparsers.add_parser('web', help='Start FastAPI web server')

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)

    if args.subcommand == 'worker':
        with closing(make_homeiot_container()) as container:
            worker = BatchWorker(
                config=container.get(Config),
                db_connector=container.get(DBConnector),
                home_service=container.get(HomeService),
                switchbot_api_client=container.get(SwitchBotApiClient),
            )
        asyncio.run(worker.start())
    elif args.subcommand == 'web':
        uvicorn.run(
            'homeiot.cli:create_web_app',
            factory=True,
            host='0.0.0.0',
            port=constants.WEB_PORT,
        )


if __name__ == '__main__':
    main(sys.argv[1:])
