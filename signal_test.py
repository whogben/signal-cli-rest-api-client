import asyncio
import base64
import json
import os
from pathlib import Path

import aiohttp
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).resolve().parent / ".env")

# Configuration from .env
SIGNAL_NUMBER = os.environ["SIGNAL_NUMBER"]
SIGNAL_URL = os.environ["SIGNAL_URL"].rstrip("/")
WS_URL = (
    SIGNAL_URL.replace("https://", "wss://", 1).replace("http://", "ws://", 1)
    + f"/v1/receive/{SIGNAL_NUMBER}"
)

# Basic Auth credentials from .env
auth_string = f"{os.environ['SIGNAL_USER']}:{os.environ['SIGNAL_PASSWORD']}"
encoded_auth = base64.b64encode(auth_string.encode("utf-8")).decode("utf-8")
headers = {"Authorization": f"Basic {encoded_auth}"}


def on_message(payload: dict) -> None:

    try:
        if "envelope" not in payload:
            return
        envelope = payload["envelope"]

        # --- 1. Standard incoming messages ---
        if "dataMessage" in envelope:
            msg_data = envelope["dataMessage"]
            sender = envelope.get("sourceNumber", "Unknown")
            text = msg_data.get("message", "")

            if text:
                print(f"\n[INCOMING MESSAGE] From: {sender} | Text: {text}")
                # Pass 'text' to your AI here

        # --- 2. SyncMessage handling (including 'Note to Self') ---
        elif "syncMessage" in envelope:
            sync_data = envelope["syncMessage"]

            # Check if the sync message claims to be a sent message
            if "sentMessage" in sync_data:
                sent_msg = sync_data["sentMessage"]
                destination = sent_msg.get("destinationNumber", "")
                text = sent_msg.get("message", "")

                if text:
                    if destination == SIGNAL_NUMBER:
                        print(f"\n[NOTE TO SELF] Text: {text}")
                        # Pass 'text' to your AI here
                    else:
                        print(
                            f"\n[OUTGOING SYNC] You sent to {destination} | Text: {text}"
                        )

            # Additionally: Check if there's a direct message body in the syncMessage
            elif "message" in sync_data:
                text = sync_data.get("message", "")
                if text:
                    print(f"\n[SYNC MESSAGE] (No explicit destination) | Text: {text}")
                    # Treat this as a generic command to the AI

            # If neither of the expected structures exists, quietly ignore it
            else:
                print(f"\n[SYNC INFO] Received malformed syncMessage: {str(sync_data)}")

        else:
            print("Received unknown message type: " + str(payload))

    except Exception as e:
        print(f"Error processing message: {e}")


async def run_websocket() -> None:
    print(f"Initializing WebSocket to {WS_URL}...")
    async with aiohttp.ClientSession() as session:
        async with session.ws_connect(
            WS_URL,
            headers=headers,
            heartbeat=30.0,
        ) as ws:
            print(f"[SYSTEM] Connected to WebSocket stream for {SIGNAL_NUMBER}!")
            print("[SYSTEM] Waiting for messages indefinitely...")
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    try:
                        payload = json.loads(msg.data)
                        on_message(payload)
                    except json.JSONDecodeError:
                        print(f"Failed to parse JSON: {msg.data}")
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    print(f"\n[WS ERROR] {ws.exception()}")
                    break
                elif msg.type in (
                    aiohttp.WSMsgType.CLOSE,
                    aiohttp.WSMsgType.CLOSING,
                    aiohttp.WSMsgType.CLOSED,
                ):
                    break
    print("\n[WS CLOSED] Connection to Signal API terminated.")


if __name__ == "__main__":
    asyncio.run(run_websocket())
