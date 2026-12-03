"""Telegram bot for Genshin Live Manager.

Runs in local-only mode (no token) by reporting status without connecting.
Commands are validated and privileged ones require the owner's numeric ID.
No command executes arbitrary shell commands.
"""
from __future__ import annotations

import logging

from app.core.config import get_settings
from bot.auth import is_authorized, auth_denied_message

log = logging.getLogger("bot.telegram")

HELP_TEXT = (
    "Genshin Live Manager\n"
    "/start - help and status\n"
    "/status - OBS, recording, stream status\n"
    "/prepare - prepare a proposed broadcast\n"
    "/preview - show current broadcast configuration\n"
    "/approve ID - approve the exact pending action\n"
    "/analytics - latest available analytics\n"
    "/recording - local recording status and path\n"
    "/stop - confirm stopping the broadcast\n"
    "/help - list commands"
)


def enabled() -> bool:
    s = get_settings()
    return bool(s.telegram_bot_token)


def build_status_text() -> str:
    from app.core.diagnostics import full_report
    r = full_report()
    return (
        f"OBS: {'installed' if r['obs_installed'] else 'missing'}\n"
        f"OBS WS: {'configured' if r['obs_ws_configured'] else 'not set'}\n"
        f"YouTube: {'authorized' if r['youtube_client_secrets'] else 'not set'}\n"
        f"Recording dir: {r['recording']['path']}\n"
        f"Free disk: {r['recording']['free_gb']} GB"
    )


def handle_command(command: str, args: str, user_id: int | str) -> str:
    """Pure command handler (testable without a network)."""
    cmd = command.lstrip("/").split("@")[0].lower()

    if cmd in ("start", "help"):
        return HELP_TEXT

    if not is_authorized(user_id):
        return auth_denied_message()

    if cmd == "status":
        return build_status_text()

    if cmd == "preview":
        from app.approvals.flow import preview
        p = preview()
        return f"Channel: {p['channel']}\nPending approvals: {len(p['pending'])}"

    if cmd == "approve":
        from app.approvals import workflow
        target = args.strip()
        ok, msg = workflow.decide_approval(target, True, str(user_id))
        return msg

    if cmd == "recording":
        from app.core.diagnostics import recording_dir_info
        info = recording_dir_info()
        return f"Recording dir: {info['path']}\nFree: {info['free_gb']} GB"

    if cmd == "stop":
        return "Reply with /approve ID to confirm stopping. The public stream will end; the local recording is kept."

    if cmd == "prepare":
        return "Use the dashboard to prepare a broadcast, then approve it here with /approve ID."

    if cmd == "analytics":
        return "Analytics are available after a completed stream via the dashboard."

    return "Unknown command. See /help."


def run_bot() -> None:
    """Entry point to run the bot with python-telegram-bot (only if configured)."""
    if not enabled():
        log.info("Telegram bot token not configured; running in local-only mode.")
        return
    from telegram.ext import Application, CommandHandler

    s = get_settings()
    app = Application.builder().token(s.telegram_bot_token).build()

    async def _cmd(update, context):
        user_id = update.effective_user.id
        text = handle_command(update.message.text, " ".join(context.args), user_id)
        await update.message.reply_text(text)

    for name in ("start", "help", "status", "preview", "approve", "recording", "stop", "prepare", "analytics"):
        app.add_handler(CommandHandler(name, _cmd))

    log.info("Telegram bot started.")
    app.run_polling()