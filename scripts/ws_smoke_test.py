import asyncio
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from typing import Optional

import websockets


HTTP_BASE = os.environ.get("NIGHTCHAT_HTTP_URL", "http://localhost")
WS_BASE = os.environ.get("NIGHTCHAT_WS_URL", "ws://localhost")


def http_json(method: str, path: str, payload: dict, token: Optional[str] = None) -> dict:
    url = f"{HTTP_BASE}{path}"
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {url} failed ({exc.code}): {body}") from exc


async def run_smoke_test() -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"ws_smoke_{suffix}@example.com"
    password = "SmokeTestPassword123!"

    http_json(
        "POST",
        "/api/accounts/register/",
        {
            "email": email,
            "password": password,
            "display_name": f"Smoke {suffix}",
            "public_key": "smoke-test-public-key",
        },
    )

    tokens = http_json(
        "POST",
        "/api/accounts/login/",
        {"email": email, "password": password},
    )
    access_token = tokens["access"]

    conv = http_json(
        "POST",
        "/api/chat/conversations/",
        {"is_group": True, "name": f"SmokeRoom-{suffix}", "members": []},
        token=access_token,
    )
    conversation_id = str(conv["id"])

    payload_b64 = base64.b64encode(f"ciphertext-{suffix}".encode("utf-8")).decode("ascii")
    ws_url = f"{WS_BASE}/ws/chat/?token={access_token}"

    async with websockets.connect(ws_url, open_timeout=10) as ws:
        await ws.send(
            json.dumps(
                {
                    "type": "message.send",
                    "conversation_id": conversation_id,
                    "content": payload_b64,
                }
            )
        )

        for _ in range(10):
            raw = await asyncio.wait_for(ws.recv(), timeout=10)
            msg = json.loads(raw)
            if msg.get("type") == "message.receive":
                assert str(msg.get("conversation")) == conversation_id, msg
                assert msg.get("content") == payload_b64, msg
                print(
                    f"SUCCESS: WebSocket round-trip verified for conversation {conversation_id} "
                    f"(message id={msg.get('id')})"
                )
                return

    raise AssertionError("Did not receive message.receive over WebSocket")


if __name__ == "__main__":
    try:
        asyncio.run(run_smoke_test())
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
