import json
import logging
import time
from functools import wraps
from typing import Any, Awaitable, Callable, Dict

from app.config.settings import settings
from app.schemas.state import TravelState

logger = logging.getLogger("app.observability")


def emit_metric(name: str, value: float, **tags: Any) -> None:
    """Emit lightweight structured metrics through the existing log pipeline."""
    payload = {
        "metric": name,
        "value": value,
        "tags": tags,
    }
    logger.info(json.dumps(payload, default=str, sort_keys=True))


def observe_node(
    node_name: str,
    node_fn: Callable[[TravelState], Awaitable[Dict[str, Any]]],
) -> Callable[[TravelState], Awaitable[Dict[str, Any]]]:
    """Wrap graph nodes with duration, failure, and checkpoint telemetry."""

    @wraps(node_fn)
    async def wrapped(state: TravelState) -> Dict[str, Any]:
        started_at = time.perf_counter()
        run_id = state.get("workflow_run_id", "unknown")
        logger.info(
            "node_start",
            extra={"node": node_name, "workflow_run_id": run_id},
        )

        try:
            update = await node_fn(state)
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            emit_metric("graph.node.duration_ms", round(elapsed_ms, 2), node=node_name, run_id=run_id)

            if elapsed_ms >= settings.SLOW_NODE_THRESHOLD_MS:
                logger.warning(
                    "slow_node",
                    extra={"node": node_name, "workflow_run_id": run_id, "duration_ms": round(elapsed_ms, 2)},
                )

            if update.get("errors"):
                emit_metric("graph.node.errors", len(update["errors"]), node=node_name, run_id=run_id)

            try:
                from app.services.state_store import state_store

                await state_store.save_checkpoint(run_id, node_name, state, update)
            except Exception as checkpoint_error:
                logger.warning(
                    "checkpoint_write_failed",
                    extra={
                        "node": node_name,
                        "workflow_run_id": run_id,
                        "error": str(checkpoint_error),
                    },
                )

            return update
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            emit_metric("graph.node.failure", 1, node=node_name, run_id=run_id)
            logger.exception(
                "node_failure",
                extra={"node": node_name, "workflow_run_id": run_id, "duration_ms": round(elapsed_ms, 2)},
            )
            raise exc

    return wrapped
