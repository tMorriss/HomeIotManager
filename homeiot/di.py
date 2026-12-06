'''Web と Worker で使う依存関係を組み立てます。'''

from dishka import Container, make_container, provide, Provider, Scope

from homeiot.clients.hue import HueClient
from homeiot.clients.ifttt import IftttClient
from homeiot.clients.switchbot import SwitchBotApiClient
from homeiot.clients.switchbot_webhook import SwitchBotWebhookClient
from homeiot.config import Config
from homeiot.db.connector import DBConnector
from homeiot.services.home_service import HomeService


class HomeIotProvider(Provider):
    scope = Scope.APP

    db_connector = provide(DBConnector)
    home_service = provide(HomeService)

    @provide
    def config(self) -> Config:
        return Config()

    @provide
    def hue_client(self, config: Config) -> HueClient:
        return HueClient(config.hue_bridge_ip, config.hue_bridge_id, config.hue_application_key)

    @provide
    def ifttt_client(self, config: Config) -> IftttClient:
        return IftttClient(config.ifttt_webhook_key)

    @provide
    def switchbot_webhook_client(self, config: Config) -> SwitchBotWebhookClient:
        return SwitchBotWebhookClient(config.switchbot_webhook_token)

    @provide
    def switchbot_api_client(self, config: Config) -> SwitchBotApiClient:
        return SwitchBotApiClient(config.switchbot_api_token, config.switchbot_api_secret)


def make_homeiot_container(dependencies: dict[type, object]) -> Container:
    '''指定されたインスタンスを優先して依存関係を解決します。'''
    context = {dependency: value for dependency, value in dependencies.items() if value is not None}
    overrides = Provider(scope=Scope.APP)
    for dependency in context:
        overrides.from_context(dependency, override=True)
    return make_container(HomeIotProvider(), overrides, context=context)
