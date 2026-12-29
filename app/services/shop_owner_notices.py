"""What waits for the owner in HSK AI Shop, told in the owner's Telegram at once.

The Shop has no chat of its own with the owner, so it hands HSK AI a short
signed list and this bot, which already writes to the admins, passes it on
(Shop S05.03a). Each line is the Shop's own sentence: what waits and the number
of the order, never the buyer. A line is told once: the last references are
kept, so a repeated request or a lost answer sends nothing twice.
"""

from __future__ import annotations

import json
import logging
from html import escape
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from sqlalchemy import select

from app.db.models.bot_setting import BotSetting
from app.repositories.bot_setting_repo import BotSettingRepository
from app.services.shop_p7 import PURPOSE_OWNER_NOTICES, P7Error, p7_config, verify_shop_token

logger = logging.getLogger(__name__)
TOLD_KEY = "shop_owner_notices_told"
KEEP = 300
MAX_NOTICES = 20


class Notice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    ref: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_:-]{1,80}$")]
    text: Annotated[str, StringConstraints(min_length=1, max_length=1000, strip_whitespace=True)]


class NoticeClaims(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, frozen=True)
    notices: Annotated[list[Notice], Field(min_length=1, max_length=MAX_NOTICES)]


def _told(raw: str | None) -> list[str]:
    try:
        refs = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        return []
    return [ref for ref in refs if isinstance(ref, str)] if isinstance(refs, list) else []


async def tell_owner(session, token: Any, settings_obj: Any, *, bot, admin_ids) -> dict:
    """Verify the Shop's list and send what the owner has not been told yet."""
    config = p7_config(settings_obj)
    if config is None or bot is None or not admin_ids:
        raise P7Error("shop_unavailable", 503)
    claims = verify_shop_token(token, config, purpose=PURPOSE_OWNER_NOTICES)
    try:
        notices = NoticeClaims.model_validate(claims).notices
    except ValidationError:
        raise P7Error("notices_invalid", 422) from None
    repo = BotSettingRepository(session)
    await repo.lock_key(TOLD_KEY)
    told = _told(await session.scalar(select(BotSetting.value).where(BotSetting.key == TOLD_KEY)))
    fresh = [notice for notice in notices if notice.ref not in told]
    if not fresh:
        return {"status": "known"}
    text = "🛍 <b>HSK AI SHOP</b>\n\n" + "\n\n".join(escape(notice.text) for notice in fresh)
    sent = 0
    for admin_id in admin_ids:
        try:
            await bot.send_message(chat_id=admin_id, text=text, parse_mode="HTML", request_timeout=8)
            sent += 1
        except Exception:  # noqa: BLE001 — one closed chat must not silence the others
            logger.warning("Shop owner notice was not delivered to one admin")
    if not sent:
        # Nothing is remembered, so the Shop's next turn tries again.
        raise P7Error("shop_unavailable", 503)
    await repo.set(TOLD_KEY, json.dumps((told + [notice.ref for notice in fresh])[-KEEP:]))
    return {"status": "told"}
