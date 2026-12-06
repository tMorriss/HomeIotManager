'''HomeIotManager - BatchWorker 単体テスト'''

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from homeiot.db.connector import LastName
from homeiot.services.batch_worker import BatchWorker


@pytest.fixture
def worker():
    return BatchWorker(
        config=MagicMock(presence_sensor_device_id='sensor-123'),
        db_connector=AsyncMock(),
        home_service=AsyncMock(),
        switchbot_api_client=AsyncMock(),
    )


@pytest.mark.asyncio
class TestBatchWorker:
    '''BatchWorker クラスの動作検証'''

    async def test_run_presence_check_once_success(self, worker):
        await worker.run_presence_check_once()
        worker.home_service.handle_presence_check.assert_awaited_once()

    @pytest.mark.parametrize(
        ('active', 'last_name'),
        [
            (True, LastName.PRESENCE_SENSOR_ACTIVE),
            (False, LastName.PRESENCE_SENSOR_INACTIVE),
        ],
    )
    async def test_check_presence_sensor_health_records_status(self, active, last_name):
        mock_config = MagicMock()
        mock_config.presence_sensor_device_id = 'sensor-123'
        mock_db = AsyncMock()
        mock_api = AsyncMock()
        mock_api.is_active.return_value = active
        worker = BatchWorker(
            config=mock_config,
            db_connector=mock_db,
            home_service=AsyncMock(),
            switchbot_api_client=mock_api,
        )

        await worker.check_presence_sensor_health()

        mock_api.is_active.assert_awaited_once_with('sensor-123')
        recorded_name, recorded_time = mock_db.set_last.await_args.args
        assert recorded_name == last_name
        assert recorded_time is not None

    async def test_check_presence_sensor_health_records_inactive_on_error(self):
        mock_config = MagicMock()
        mock_config.presence_sensor_device_id = 'sensor-123'
        mock_db = AsyncMock()
        mock_api = AsyncMock()
        mock_api.is_active.side_effect = RuntimeError('API failure')
        worker = BatchWorker(
            config=mock_config,
            db_connector=mock_db,
            home_service=AsyncMock(),
            switchbot_api_client=mock_api,
        )

        await worker.check_presence_sensor_health()

        mock_db.set_last.assert_awaited_once()
        assert mock_db.set_last.await_args.args[0] == LastName.PRESENCE_SENSOR_INACTIVE

    async def test_run_presence_check_once_exception_handled(self, worker, caplog):
        '''在室確認中の例外がログに記録され、捕捉されることの検証'''
        worker.home_service.handle_presence_check.side_effect = Exception('Presence check error')

        await worker.run_presence_check_once()
        assert 'Error occurred during presence check' in caplog.text

    async def test_periodic_loop_logs_operation_error_and_continues(self, worker, monkeypatch, caplog):
        worker.running = True

        async def fail_operation():
            raise RuntimeError('periodic operation failed')

        async def stop_after_first_wait(awaitable, timeout):
            awaitable.close()
            worker.running = False
            raise asyncio.TimeoutError

        monkeypatch.setattr('asyncio.wait_for', stop_after_first_wait)

        await worker._run_periodic_loop(1, fail_operation, 'test_loop')

        assert 'Error occurred in test_loop loop' in caplog.text

    async def test_start_loop_and_stop(self, worker, monkeypatch):
        '''start 実行後に一定回数ループが動作し、request_stop で安全に停止することの検証'''
        monkeypatch.setattr('homeiot.constants.PRESENCE_CHECK_INTERVAL_SECONDS', 1)

        call_count = 0

        async def fake_check():
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                worker.request_stop()

        worker.home_service.handle_presence_check.side_effect = fake_check

        await worker.start()

        assert call_count == 2
        assert worker.running is False
        worker.switchbot_api_client.is_active.assert_awaited_once_with('sensor-123')
        worker.home_service.close.assert_awaited_once()
        worker.db.close.assert_awaited_once()
        worker.switchbot_api_client.close.assert_awaited_once()

    async def test_setup_signal_handlers(self, worker):
        '''_setup_signal_handlers が例外なく実行されることの検証'''
        worker._setup_signal_handlers()

    async def test_setup_signal_handlers_not_implemented(self, worker):
        '''add_signal_handler が NotImplementedError を投げても捕捉されることの検証'''
        with patch('asyncio.get_running_loop') as mock_get_loop:
            mock_loop = MagicMock()
            mock_loop.add_signal_handler.side_effect = NotImplementedError
            mock_get_loop.return_value = mock_loop
            worker._setup_signal_handlers()

    async def test_stop(self, worker):
        '''stop メソッドがすべてのクライアントと DB リソースのクローズを呼び出すことの検証'''
        worker.running = True

        await worker.stop()
        assert worker.running is False
        worker.home_service.close.assert_awaited_once()
        worker.switchbot_api_client.close.assert_awaited_once()
        worker.db.close.assert_awaited_once()

    async def test_stop_continues_closing_on_error(self, worker, caplog):
        '''一部のリソースクローズが失敗しても残りのリソースがクローズされることの検証'''
        worker.home_service.close.side_effect = RuntimeError('service close failed')
        worker.running = True

        await worker.stop()
        assert worker.running is False
        worker.home_service.close.assert_awaited_once()
        worker.switchbot_api_client.close.assert_awaited_once()
        worker.db.close.assert_awaited_once()
        assert 'Error occurred while closing resource' in caplog.text
        assert any(record.exc_info and record.exc_info[0] is RuntimeError for record in caplog.records)
