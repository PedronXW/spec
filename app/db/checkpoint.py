"""Checkpointer LangGraph sobre SQLAlchemy (mesma engine do app)."""

import base64
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from typing import Any

from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
)
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.types import RunnableConfig
from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base, engine, sessionmaker

SERIALIZER = JsonPlusSerializer()


def _encode(data: Any) -> str:
    """Serializa com o serializer do langgraph e codifica em base64 (Text-friendly)."""
    _type, blob = SERIALIZER.dumps_typed(data)
    if _type not in _ALLOWED_TYPES:
        raise ValueError(f"tipo de serialização não permitido: {_type}")
    return f"{_type}:{base64.b64encode(blob).decode('ascii')}"


_ALLOWED_TYPES = {"json", "msgpack"}


def _decode(raw: str) -> Any:
    _type, payload = raw.split(":", 1)
    if _type not in _ALLOWED_TYPES:
        raise ValueError(f"tipo de checkpoint não permitido: {_type}")
    return SERIALIZER.loads_typed((_type, base64.b64decode(payload.encode("ascii"))))


class CheckpointRow(Base):
    __tablename__ = "checkpoints"

    thread_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    checkpoint_ns: Mapped[str] = mapped_column(String(64), primary_key=True, default="")
    checkpoint_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    parent_checkpoint_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    checkpoint: Mapped[str] = mapped_column(Text)
    checkpoint_meta: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class SqlAlchemyCheckpointSaver(BaseCheckpointSaver):
    """Persiste checkpoints na tabela `checkpoints` via SQLAlchemy."""

    def __init__(self) -> None:
        super().__init__(serde=SERIALIZER)
        self._session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    @staticmethod
    def _thread(config: RunnableConfig) -> str:
        return config["configurable"]["thread_id"]  # type: ignore[index]

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: dict[str, Any],
    ) -> RunnableConfig:
        thread_id = self._thread(config)
        checkpoint_id = checkpoint["id"]
        parent_id = config.get("configurable", {}).get("checkpoint_id")  # type: ignore[union-attr]

        with self._session_factory() as db:
            existing = db.get(CheckpointRow, (thread_id, "", checkpoint_id))
            if existing is not None:
                return {"configurable": {"thread_id": thread_id, "checkpoint_id": checkpoint_id}}

            row = CheckpointRow(
                thread_id=thread_id,
                checkpoint_id=checkpoint_id,
                parent_checkpoint_id=parent_id,
                checkpoint=_encode(checkpoint),
                checkpoint_meta=_encode(metadata),
            )
            db.add(row)
            db.commit()

        return {"configurable": {"thread_id": thread_id, "checkpoint_id": checkpoint_id}}

    def get_tuple(self, config: RunnableConfig) -> CheckpointTuple | None:
        from sqlalchemy import select

        thread_id = self._thread(config)
        checkpoint_id = config.get("configurable", {}).get("checkpoint_id")  # type: ignore[union-attr]

        with self._session_factory() as db:
            stmt = (
                select(CheckpointRow)
                .where(
                    CheckpointRow.thread_id == thread_id,
                    CheckpointRow.checkpoint_id == checkpoint_id,
                )
                .limit(1)
                if checkpoint_id
                else select(CheckpointRow)
                .where(CheckpointRow.thread_id == thread_id)
                .order_by(CheckpointRow.created_at.desc())
                .limit(1)
            )
            row = db.execute(stmt).scalar_one_or_none()

        if row is None:
            return None

        checkpoint = _decode(row.checkpoint)
        metadata = _decode(row.checkpoint_meta)
        config_out: RunnableConfig = {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": row.checkpoint_ns,
                "checkpoint_id": row.checkpoint_id,
            }
        }
        parent_config: RunnableConfig | None = (
            {"configurable": {"thread_id": thread_id, "checkpoint_ns": row.checkpoint_ns, "checkpoint_id": row.parent_checkpoint_id}}
            if row.parent_checkpoint_id
            else None
        )
        return CheckpointTuple(
            config=config_out,
            checkpoint=checkpoint,
            metadata=metadata,
            parent_config=parent_config,
        )

    def put_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        # sem streaming nesta fase; writes intermediários são ignorados (apenas checkpoints)
        return None

    def list(
        self,
        config: RunnableConfig | None,
        *,
        filter: dict[str, Any] | None = None,
        before: RunnableConfig | None = None,
        limit: int | None = None,
    ) -> Iterator[CheckpointTuple]:
        return iter([])