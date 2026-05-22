import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from app.cache.redis_client import cache_manager
from app.config.settings import settings
from app.schemas.state import TravelState

logger = logging.getLogger(__name__)


def _json_safe(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v) for v in value]
    return value


class StateStore:
    """Redis-backed workflow state store with in-memory fallback through CacheManager."""

    def _checkpoint_key(self, run_id: str, node_name: str) -> str:
        return f"state:{run_id}:{node_name}"

    def _index_key(self, run_id: str) -> str:
        return f"state:{run_id}:index"

    async def save_checkpoint(
        self,
        run_id: str,
        node_name: str,
        state: TravelState,
        update: Dict[str, Any],
    ) -> None:
        if not run_id or run_id == "unknown":
            return

        checkpoint = {
            "run_id": run_id,
            "node": node_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "state_keys": sorted(state.keys()),
            "update": _json_safe(update),
        }
        ttl = settings.STATE_CHECKPOINT_TTL_SECONDS
        await cache_manager.set(self._checkpoint_key(run_id, node_name), checkpoint, expire_seconds=ttl)

        existing = await self.load_index(run_id)
        if node_name not in existing:
            existing.append(node_name)
            await cache_manager.set(self._index_key(run_id), existing, expire_seconds=ttl)

    async def load_checkpoint(self, run_id: str, node_name: str) -> Optional[Dict[str, Any]]:
        raw = await cache_manager.get(self._checkpoint_key(run_id, node_name))
        if not raw:
            return None
        return json.loads(raw)

    async def load_index(self, run_id: str) -> List[str]:
        raw = await cache_manager.get(self._index_key(run_id))
        if not raw:
            return []
        try:
            loaded = json.loads(raw)
            return loaded if isinstance(loaded, list) else []
        except json.JSONDecodeError:
            logger.warning("Invalid state index payload for run_id=%s", run_id)
            return []


state_store = StateStore()
