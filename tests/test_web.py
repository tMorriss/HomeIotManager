'''HomeIotManager - Web 層 単体テスト'''

import logging
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from homeiot.app import create_app
from homeiot.cli import create_web_app
from homeiot.clients.switchbot_webhook import SwitchBotWebhookError, SwitchBotWebhookResult
from homeiot.config import Config
from homeiot.db.connector import PresenceSensorValue


class TestWebApp:
    '''Web サーバー・エンドポイントの単体テスト'''

    @pytest.fixture
    def app_setup(self, mocker):
        mock_config = mocker.MagicMock(spec=Config)
        mock_config.switchbot_webhook_token = 'secret_token'
        mock_db = mocker.MagicMock()
        mock_db.add_presence_sensor_log = mocker.AsyncMock()
        mock_db.close = mocker.AsyncMock()
        mock_switchbot_client = mocker.MagicMock()
        mock_home_service = mocker.MagicMock()
        mock_home_service.is_present = mocker.AsyncMock(return_value=False)
        mock_home_service.handle_presence_check = mocker.AsyncMock()
        mock_home_service.close = mocker.AsyncMock()

        app = create_app(
            config=mock_config,
            db_connector=mock_db,
            switchbot_client=mock_switchbot_client,
            home_service=mock_home_service,
        )
        client = TestClient(app, raise_server_exceptions=False)
        return (
            app,
            client,
            mock_config,
            mock_db,
            mock_switchbot_client,
            mock_home_service,
        )

    def test_switchbot_webhook_unauthorized_missing_token(self, app_setup):
        '''トークンなしで POST /switchbot/all を呼び出した場合 401 になるか'''
        _, client, _, _, mock_switchbot_client, _ = app_setup
        mock_switchbot_client.verify_token.return_value = False

        response = client.post('/switchbot/all')
        assert response.status_code == 401
        assert response.json() == {'detail': 'Unauthorized'}
        mock_switchbot_client.verify_token.assert_called_with(None)

    def test_switchbot_webhook_unauthorized_invalid_token(self, app_setup):
        '''無効なトークンで POST /switchbot/all を呼び出した場合 401 になるか'''
        _, client, _, _, mock_switchbot_client, _ = app_setup
        mock_switchbot_client.verify_token.return_value = False

        response = client.post('/switchbot/all?token=wrong_token')
        assert response.status_code == 401
        assert response.json() == {'detail': 'Unauthorized'}
        mock_switchbot_client.verify_token.assert_called_with('wrong_token')

    def test_switchbot_webhook_success_motion_detected(self, app_setup):
        '''有効なトークンかつ人感センサー検知時の正常系テスト'''
        _, client, _, _, mock_switchbot_client, mock_home_service = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='WoPresence',
            detection_state='DETECTED',
        )
        mock_home_service.handle_presence_check.return_value = True

        payload = {
            'eventType': 'changeReport',
            'eventVersion': '1',
            'context': {'deviceType': 'WoPresence', 'detectionState': 'DETECTED'},
        }

        response = client.post('/switchbot/all?token=secret_token', json=payload)
        assert response.status_code == 204
        assert response.text == ''
        mock_home_service.is_present.assert_awaited_once_with()
        mock_home_service.handle_presence_check.assert_called_once_with(motion_detected=True)

    def test_switchbot_webhook_success_no_motion_detected(self, app_setup):
        '''有効なトークンでセンサー検知なし（Invalid JSONを含む）の場合の正常系テスト'''
        _, client, _, _, mock_switchbot_client, mock_home_service = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='WoPresence',
            detection_state='NOT_DETECTED',
        )
        mock_home_service.handle_presence_check.return_value = False

        response = client.post('/switchbot/all?token=secret_token', json={})
        assert response.status_code == 204
        assert response.text == ''
        mock_home_service.is_present.assert_not_called()
        mock_home_service.handle_presence_check.assert_not_called()

    def test_switchbot_webhook_handles_invalid_json_body(self, app_setup):
        _, client, _, _, mock_switchbot_client, _ = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='OtherDevice',
            detection_state='UNKNOWN',
        )

        response = client.post(
            '/switchbot/all?token=secret_token',
            content='{invalid json',
            headers={'content-type': 'application/json'},
        )

        assert response.status_code == 204
        mock_switchbot_client.parse_webhook_payload.assert_called_once_with({})

    def test_switchbot_webhook_ignores_unsupported_presence_sensor_state(self, app_setup, caplog):
        _, client, _, mock_db, mock_switchbot_client, _ = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='Presence Sensor',
            detection_state='UNKNOWN',
        )

        response = client.post('/switchbot/all?token=secret_token', json={})

        assert response.status_code == 204
        assert 'Ignoring unsupported Presence Sensor state: UNKNOWN' in caplog.text
        mock_db.add_presence_sensor_log.assert_not_awaited()

    def test_switchbot_webhook_motion_triggers_presence_check_when_phone_absent(self, app_setup):
        _, client, _, _, mock_switchbot_client, mock_home_service = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='WoPresence',
            detection_state='DETECTED',
        )
        mock_home_service.is_present.return_value = False

        response = client.post('/switchbot/all?token=secret_token', json={})

        assert response.status_code == 204
        mock_home_service.is_present.assert_awaited_once_with()
        mock_home_service.handle_presence_check.assert_awaited_once_with(motion_detected=True)

    @pytest.mark.parametrize(
        ('state', 'value'),
        [
            ('DETECTED', PresenceSensorValue.DETECTED),
            ('NOT_DETECTED', PresenceSensorValue.NOT_DETECTED),
        ],
    )
    def test_switchbot_webhook_saves_presence_sensor_pro_state(self, app_setup, state, value):
        _, client, _, mock_db, mock_switchbot_client, mock_home_service = app_setup
        mock_switchbot_client.verify_token.return_value = True
        sample_time = datetime(2026, 11, 8, 22, 12, 21, 40000)
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='Presence Sensor',
            detection_state=state,
            sample_time=sample_time,
        )
        payload = {
            'eventType': 'changeReport',
            'eventVersion': '1',
            'context': {'deviceType': 'Presence Sensor', 'detectionState': state},
        }

        response = client.post('/switchbot/all?token=secret_token', json=payload)

        assert response.status_code == 204
        mock_db.add_presence_sensor_log.assert_awaited_once_with(value, sample_time)
        mock_home_service.is_present.assert_not_called()
        mock_home_service.handle_presence_check.assert_not_called()

    def test_switchbot_webhook_logs_serialized_request_body(self, app_setup, caplog):
        '''リクエスト本文が改行なしの JSON として info ログに記録されるか'''
        _, client, _, _, mock_switchbot_client, _ = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='OtherDevice',
            detection_state='UNKNOWN',
        )
        caplog.set_level(logging.INFO, logger='homeiot.web.webhook')

        payload = {'message': '在宅確認', 'nested': {'count': 1}}
        response = client.post('/switchbot/all?token=secret_token', json=payload)

        assert response.status_code == 204
        assert [record.getMessage() for record in caplog.records] == [
            'SwitchBot webhook request body: {"message": "在宅確認", "nested": {"count": 1}}',
        ]

    def test_switchbot_webhook_skips_motion_when_phone_is_present(self, app_setup):
        _, client, _, _, mock_switchbot_client, mock_home_service = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='WoPresence',
            detection_state='DETECTED',
        )
        mock_home_service.is_present.return_value = True

        response = client.post('/switchbot/all?token=secret_token', json={})

        assert response.status_code == 204
        mock_home_service.is_present.assert_awaited_once_with()
        mock_home_service.handle_presence_check.assert_not_called()

    def test_switchbot_webhook_rejects_invalid_payload(self, app_setup):
        _, client, _, _, mock_switchbot_client, mock_home_service = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.side_effect = SwitchBotWebhookError('invalid eventVersion')

        response = client.post('/switchbot/all?token=secret_token', json={})

        assert response.status_code == 400
        mock_home_service.is_present.assert_not_called()
        mock_home_service.handle_presence_check.assert_not_called()

    def test_switchbot_webhook_internal_server_error(self, app_setup):
        '''サービス処理中に例外が発生した場合に 500 エラーになるかのテスト'''
        _, client, _, _, mock_switchbot_client, mock_home_service = app_setup
        mock_switchbot_client.verify_token.return_value = True
        mock_switchbot_client.parse_webhook_payload.return_value = SwitchBotWebhookResult(
            device_type='WoPresence',
            detection_state='DETECTED',
        )
        mock_home_service.is_present.return_value = False
        mock_home_service.handle_presence_check.side_effect = RuntimeError('Internal error')

        response = client.post('/switchbot/all?token=secret_token', json={})
        assert response.status_code == 500
        assert response.json() == {'detail': 'Internal Server Error'}

    def test_create_web_app_resolves_dependencies(self, mocker):
        '''起動用ファクトリが Web の依存関係を解決することの検証'''
        mock_config_cls = mocker.patch('homeiot.di.Config')
        mock_sb_cls = mocker.patch('homeiot.di.SwitchBotWebhookClient')
        mock_hue_cls = mocker.patch('homeiot.di.HueClient')
        mock_ifttt_cls = mocker.patch('homeiot.di.IftttClient')

        mock_cfg = mocker.MagicMock()
        mock_cfg.switchbot_webhook_token = 'token'
        mock_cfg.hue_bridge_ip = '192.168.1.1'
        mock_cfg.hue_bridge_id = 'bridge-id'
        mock_cfg.hue_application_key = 'application-key'
        mock_cfg.ifttt_webhook_key = 'key'
        mock_config_cls.return_value = mock_cfg

        app = create_web_app()

        mock_config_cls.assert_called_once()
        mock_sb_cls.assert_called_once_with('token')
        mock_hue_cls.assert_called_once_with('192.168.1.1', 'bridge-id', 'application-key')
        mock_ifttt_cls.assert_called_once_with('key')

        assert app.state.config_obj is mock_cfg
        assert app.state.home_service.config is mock_cfg
        assert app.state.home_service.db is app.state.db_connector
        assert app.state.home_service.hue_client is mock_hue_cls.return_value
        assert app.state.home_service.ifttt_client is mock_ifttt_cls.return_value
        assert app.state.switchbot_client is mock_sb_cls.return_value

    def test_lifespan_closes_resources_on_shutdown(self, app_setup):
        '''Web アプリケーション終了時に home_service と db_connector がクローズされることの検証'''
        app, _, _, mock_db, _, mock_home_service = app_setup

        with TestClient(app, raise_server_exceptions=False):
            pass

        mock_home_service.close.assert_awaited_once_with()
        mock_db.close.assert_awaited_once_with()

    def test_lifespan_closes_remaining_resources_on_error(self, app_setup, caplog):
        '''一部のリソースクローズが失敗しても残りのリソースがクローズされることの検証'''
        app, _, _, mock_db, _, mock_home_service = app_setup
        mock_home_service.close.side_effect = RuntimeError('service close failed')

        with TestClient(app, raise_server_exceptions=False):
            pass

        mock_home_service.close.assert_awaited_once_with()
        mock_db.close.assert_awaited_once_with()
        assert 'Error occurred while closing resource' in caplog.text
        assert any(record.exc_info and record.exc_info[0] is RuntimeError for record in caplog.records)
