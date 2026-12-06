'''HomeIotManager - FastAPI アプリケーションファクトリ モジュール

FastAPI アプリケーションの生成、環境設定、ルーターの登録を行います。
'''

import logging
from contextlib import asynccontextmanager, closing
from typing import Optional

from fastapi import FastAPI

from homeiot.clients.switchbot_webhook import SwitchBotWebhookClient
from homeiot.config import Config
from homeiot.db.connector import DBConnector
from homeiot.di import make_homeiot_container
from homeiot.services.home_service import HomeService
from homeiot.web.webhook import webhook_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    '''FastAPI アプリケーションのライフサイクルを管理し、終了時にリソースを解放します。'''
    try:
        yield
    finally:
        for close_fn in (
            app.state.home_service.close,
            app.state.db_connector.close,
        ):
            try:
                await close_fn()
            except Exception as exc:
                logger.error('Error occurred while closing resource: %s', exc, exc_info=True)


def create_app(
    config: Optional[Config] = None,
    db_connector: Optional[DBConnector] = None,
    switchbot_client: Optional[SwitchBotWebhookClient] = None,
    home_service: Optional[HomeService] = None,
) -> FastAPI:
    '''FastAPI アプリケーションインスタンスを生成・構築します。'''
    app = FastAPI(
        title='HomeIotManager',
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    with closing(make_homeiot_container({
        Config: config,
        DBConnector: db_connector,
        SwitchBotWebhookClient: switchbot_client,
        HomeService: home_service,
    })) as container:
        app.state.config_obj = container.get(Config)
        app.state.db_connector = container.get(DBConnector)
        app.state.switchbot_client = container.get(SwitchBotWebhookClient)
        app.state.home_service = container.get(HomeService)

    app.include_router(webhook_router)

    return app
