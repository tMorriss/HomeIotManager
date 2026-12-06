'''HomeIotManager - FastAPI アプリケーションファクトリ モジュール

FastAPI アプリケーションの生成、環境設定、ルーターの登録を行います。
'''

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from homeiot.clients.switchbot_webhook import SwitchBotWebhookClient
from homeiot.config import Config
from homeiot.db.connector import DBConnector
from homeiot.services.home_service import HomeService
from homeiot.web.webhook import webhook_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    '''FastAPI アプリケーションのライフサイクルを管理し、終了時にリソースを解放します。'''
    try:
        yield
    finally:
        close_fns = (
            app.state.home_service.close,
            app.state.db_connector.close,
        )
        results = await asyncio.gather(
            *(close_fn() for close_fn in close_fns),
            return_exceptions=True,
        )
        for result in results:
            if isinstance(result, Exception):
                exc = result
                logger.error(
                    'Error occurred while closing resource: %s',
                    exc,
                    exc_info=(type(exc), exc, exc.__traceback__),
                )


def create_app(
    config: Config,
    db_connector: DBConnector,
    switchbot_client: SwitchBotWebhookClient,
    home_service: HomeService,
) -> FastAPI:
    '''FastAPI アプリケーションインスタンスを生成・構築します。'''
    app = FastAPI(
        title='HomeIotManager',
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    app.state.config_obj = config
    app.state.db_connector = db_connector
    app.state.switchbot_client = switchbot_client
    app.state.home_service = home_service

    app.include_router(webhook_router)

    return app
