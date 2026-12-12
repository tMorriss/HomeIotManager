import os
import re
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest


@pytest.fixture
def webhook_url(tmp_path):
    '''ダミー設定で Web サーバーを起動し、ループバック上の URL を返す。'''
    env_file = Path(__file__).resolve().parents[1] / '.env.example'
    settings = dict(line.split('=', 1) for line in env_file.read_text().splitlines() if line and not line.startswith('#'))
    log_path = tmp_path / 'uvicorn.log'
    with log_path.open('w') as log:
        with subprocess.Popen(
            [
                sys.executable, '-m', 'uvicorn', 'homeiot.cli:create_web_app', '--factory',
                '--host', '127.0.0.1', '--port', '0',
            ],
            env={**os.environ, **settings},
            stdout=log,
            stderr=subprocess.STDOUT,
        ) as server:
            try:
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline and server.poll() is None:
                    match = re.search(r'Uvicorn running on (http://127\.0\.0\.1:\d+)', log_path.read_text())
                    if match:
                        yield f'{match[1]}/switchbot/all', settings['SWITCHBOT_WEBHOOK_TOKEN']
                        return
                    time.sleep(0.05)
                pytest.fail(f'Web サーバーが起動しませんでした。\n{log_path.read_text()}')
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def test_switchbot_webhook_over_http(webhook_url):
    url, token = webhook_url
    event = {
        'eventType': 'changeReport',
        'eventVersion': '1',
        'context': {'deviceType': 'WoPresence', 'detectionState': 'NOT_DETECTED'},
    }

    with httpx.Client(trust_env=False) as client:
        assert client.post(url, json=event).status_code == 401
        assert client.post(url, params={'token': token}, json={}).status_code == 400
        response = client.post(url, params={'token': token}, json=event)

    assert response.status_code == 204
    assert response.content == b''
