"""WS /ws/simulation/{id} — Real-time simulation event stream via WebSocket."""

from __future__ import annotations

import asyncio
import json

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.api.deps import get_swarm_engine
from backend.swarm.engine import SwarmEngine

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws/simulation/{simulation_id}")
async def simulation_websocket(
    websocket: WebSocket,
    simulation_id: str,
) -> None:
    """WebSocket endpoint for real-time simulation event streaming.

    Clients connect to receive live updates during a swarm simulation:
    - round_complete: After each round with consensus score and topics
    - agent_interaction: Individual agent messages and reactions
    - consensus_update: Consensus score changes
    - simulation_complete: Final results

    Protocol:
    1. Client connects to ws://host/ws/simulation/{id}
    2. Server pushes events as JSON messages
    3. Client can send {"action": "ping"} for keepalive
    4. Server sends {"type": "error", "message": "..."} on errors
    """
    await websocket.accept()
    logger.info("websocket_connected", simulation_id=simulation_id)

    engine = get_swarm_engine()

    try:
        event_queue = await engine.get_simulation_events(simulation_id)

        await websocket.send_json({
            "type": "connected",
            "simulation_id": simulation_id,
            "message": "Connected to simulation event stream",
        })

        while True:
            # Check for incoming client messages
            client_msg = None
            try:
                client_msg = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

            if client_msg:
                try:
                    data = json.loads(client_msg)
                    if data.get("action") == "ping":
                        await websocket.send_json({"type": "pong"})
                    elif data.get("action") == "close":
                        break
                except (json.JSONDecodeError, ValueError):
                    pass

            # Check for simulation events
            try:
                event = event_queue.get_nowait()
                await websocket.send_json(event)
                if event.get("type") == "simulation_complete":
                    await websocket.send_json({
                        "type": "stream_end",
                        "simulation_id": simulation_id,
                    })
                    break
            except asyncio.QueueEmpty:
                await asyncio.sleep(0.5)
                await websocket.send_json({"type": "heartbeat"})

    except WebSocketDisconnect:
        logger.info("websocket_disconnected", simulation_id=simulation_id)
    except Exception as e:
        logger.error("websocket_error", simulation_id=simulation_id, error=str(e))
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        logger.info("websocket_closed", simulation_id=simulation_id)
