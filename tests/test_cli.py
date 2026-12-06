'''HomeIotManager - CLI 単体テスト'''

import logging
from unittest.mock import MagicMock, patch

import pytest

from homeiot import cli


class TestCLI:
    '''CLI エントリーポイントのテスト'''

    @patch('homeiot.cli.make_homeiot_container')
    @patch('homeiot.cli.BatchWorker')
    @patch('asyncio.run')
    @patch('homeiot.cli.logging.basicConfig')
    def test_main_worker_subcommand(self, mock_basic_config, mock_asyncio_run, mock_batch_worker, mock_make_container):
        '''worker サブコマンドで BatchWorker.start が非同期実行されることの検証'''
        mock_worker_instance = MagicMock()
        mock_batch_worker.return_value = mock_worker_instance

        container = mock_make_container.return_value
        dependencies = {
            dependency: MagicMock()
            for dependency in (cli.Config, cli.DBConnector, cli.HomeService, cli.SwitchBotApiClient)
        }
        container.get.side_effect = dependencies.__getitem__

        cli.main(['worker'])

        mock_basic_config.assert_called_once_with(level=logging.INFO)
        mock_batch_worker.assert_called_once_with(
            config=dependencies[cli.Config],
            db_connector=dependencies[cli.DBConnector],
            home_service=dependencies[cli.HomeService],
            switchbot_api_client=dependencies[cli.SwitchBotApiClient],
        )
        container.close.assert_called_once_with()
        mock_asyncio_run.assert_called_once_with(mock_worker_instance.start())

    @patch('uvicorn.run')
    @patch('homeiot.cli.logging.basicConfig')
    def test_main_web_subcommand(self, mock_basic_config, mock_uvicorn_run):
        '''web サブコマンドで uvicorn.run が呼び出されることの検証'''
        cli.main(['web'])

        mock_basic_config.assert_called_once_with(level=logging.INFO)
        mock_uvicorn_run.assert_called_once_with(
            'homeiot.cli:create_web_app',
            factory=True,
            host='0.0.0.0',
            port=cli.constants.WEB_PORT,
        )

    def test_main_invalid_subcommand(self):
        '''無効なサブコマンドで SystemExit が発生することの検証'''
        with pytest.raises(SystemExit):
            cli.main(['invalid'])

    def test_main_block_execution(self, monkeypatch):
        '''if __name__ == "__main__" ブロックの実行テスト'''
        monkeypatch.setenv('DB_HOST', 'localhost')
        monkeypatch.setenv('DB_PORT', '3306')
        monkeypatch.setenv('DB_USER', 'root')
        monkeypatch.setenv('DB_PASS', 'pass')
        monkeypatch.setenv('DB_NAME', 'homeiot')
        monkeypatch.setenv('TARGET_PHONE_IPS', '192.168.111.51')
        monkeypatch.setenv('HUE_BRIDGE_IP', '192.168.111.100')
        monkeypatch.setenv('HUE_BRIDGE_ID', 'bridge-id')
        monkeypatch.setenv('HUE_APPLICATION_KEY', 'application-key')
        monkeypatch.setenv('HUE_ON_GROUPED_LIGHT_RESOURCE_ID', 'on-group-id')
        monkeypatch.setenv('HUE_OFF_GROUPED_LIGHT_RESOURCE_ID', 'off-group-id')
        monkeypatch.setenv('HUE_ON_SCENE_RESOURCE_ID', 'scene-id')
        monkeypatch.setenv('IFTTT_WEBHOOK_KEY', 'iftttkey')
        monkeypatch.setenv('SWITCHBOT_WEBHOOK_TOKEN', 'token123')

        with patch('sys.argv', ['homeiot', 'worker']):
            with patch('homeiot.services.batch_worker.BatchWorker') as mock_worker:
                with patch('asyncio.run') as mock_asyncio_run:
                    globs = {'__name__': '__main__'}
                    with open('homeiot/cli.py', encoding='utf-8') as cli_file:
                        exec(compile(cli_file.read(), 'homeiot/cli.py', 'exec'), globs)
                    mock_worker.assert_called_once()
                    dependencies = mock_worker.call_args.kwargs
                    assert dependencies['home_service'].config is dependencies['config']
                    assert dependencies['home_service'].db is dependencies['db_connector']
                    mock_asyncio_run.assert_called_once()
