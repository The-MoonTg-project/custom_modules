import asyncio
import os
import shutil
import subprocess
import sys
from pathlib import Path

import psutil
from pyrogram import Client, filters
from pyrogram.types import Message
from utils.db import db
from utils.scripts import format_exc, import_library, run_cmd

from utils import config, modules_help, prefix

ALLOWED_HANDLERS = [".", ",", "!", ";", "@", "#"]

AUTH_COOKIE_NAMES = {
    "SAPISID",
    "SSID",
    "HSID",
    "APISID",
    "SID",
    "LSID",
    "__Secure-1PSID",
    "__Secure-3PSID",
}
COOKIES_PATH = Path.cwd() / "www.youtube.com_cookies.txt"


def _parse_cookies(content: str):
    names = []
    for line in content.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 7:
            continue
        names.append(parts[5])
    return len(names), bool(set(names) & AUTH_COOKIE_NAMES)


def _ensure_cookies_file():
    env_path = os.environ.get("YTDLP_COOKIES")
    path = Path(env_path) if env_path else COOKIES_PATH
    try:
        if path.exists() and _parse_cookies(
            path.read_text(encoding="utf-8", errors="ignore")
        )[1]:
            return
    except OSError:
        pass
    content = db.get("custom.musicbot", "yt_cookies", "")
    if content and _parse_cookies(content)[1]:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_name(path.name + ".tmp")
        tmp_path.write_text(content, encoding="utf-8")
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, path)


@Client.on_message(filters.command("musicbot", prefix) & filters.me)
async def musicbot(client: Client, message: Message):
    user = await client.get_me()
    user_id = user.id
    music_handler = db.get("custom.musicbot", "music_handler", "")
    if config.second_session == "":
        return await message.edit("<code>Second session string is not set.</code>")
    if music_handler == "":
        return await message.edit(
            "<b>Music handler is not set.</b>\nYou can set it using <code>.set_mhandler [your handler]</code> command.\nAllowed handlers are <code>. , ! ; @ #</code>"
        )
    if music_handler not in ALLOWED_HANDLERS:
        return await message.edit(
            "<code>Invalid music handler in config, please update.</code>"
        )
    if music_handler == str(prefix):
        return await message.edit(
            "<code>Music handler cannot be the same as main prefix.</code>"
        )
    if shutil.which("termux-setup-storage"):
        return await message.edit("<code>Termux is not supported.</code>")

    try:
        await message.edit("<code>Processing...</code>")
        if (
            not os.path.exists("musicbot")
            or len(message.command) > 1
            and message.command[1] == "re"
        ):
            await message.edit("Setting up music bot...")
            if os.path.exists("musicbot"):
                shutil.rmtree("musicbot")
            subprocess.run(
                ["git", "clone", "https://github.com/The-MoonTg-project/musicbot.git"]
            )
            shutil.rmtree("musicbot/.git")
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    "-r",
                    "requirements.txt",
                ],
                cwd="musicbot",
            )
            with open("musicbot/config/config.py", "w") as f:
                f.write(f"API_ID: int = {config.api_id}\n")
                f.write(f"API_HASH: str = '{config.api_hash}'\n")
                f.write(f"SESSION_STRING: str = '{config.second_session}'\n")
                f.write(f"PREFIX: str = str('{music_handler}')\n")
                f.write("RPREFIX: str = str('$')\n")
                f.write(f"OWNER_ID: list[int] = [int('{user_id}')]\n")
                f.write("LOG_FILE_NAME: str = 'musicbot.txt'\n")
            # if os.path.exists('www.youtube.com_cookies.txt'):
            #     shutil.copy('www.youtube.com_cookies.txt', 'musicbot/www.youtube.com_cookies.txt')
            return await message.edit("Music bot setup completed.")

        if len(message.command) == 1:
            return await message.edit("Music bot is already set up.")

        if len(message.command) > 1 and message.command[1] in ["on", "start"]:
            music_bot_pid = db.get("custom.musicbot", "music_bot_pid", None)
            if music_bot_pid is not None and not psutil.pid_exists(music_bot_pid):
                db.remove("custom.musicbot", "music_bot_pid")
                music_bot_pid = None
            if music_bot_pid is None:
                await message.edit("Starting music bot...")
                _ensure_cookies_file()
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pip",
                        "install",
                        "-r",
                        "requirements.txt",
                    ],
                    cwd="musicbot",
                )
                music_bot_process = subprocess.Popen(
                    [sys.executable, "-m", "YMusic"], cwd="musicbot"
                )
                await asyncio.sleep(3)
                db.set("custom.musicbot", "music_bot_pid", music_bot_process.pid)
                return await message.edit("Music bot started in the background.")
            return await message.edit("Music bot is already running.")
        elif len(message.command) > 1 and message.command[1] in ["off", "stop"]:
            music_bot_pid = db.get("custom.musicbot", "music_bot_pid", None)
            if music_bot_pid is None:
                return await message.edit(
                    "Music bot is not running. Please turn on musicbot first."
                )
            try:
                music_bot_process = psutil.Process(music_bot_pid)
                music_bot_process.terminate()
                db.remove("custom.musicbot", "music_bot_pid")
            except psutil.NoSuchProcess:
                db.remove("custom.musicbot", "music_bot_pid")
                return await message.edit(
                    "Music bot is not running. Please turn on musicbot first."
                )
            db.remove("custom.musicbot", "music_bot_pid")
            return await message.edit("Music bot stopped.")
        elif len(message.command) > 1 and message.command[1] == "restart":
            music_bot_pid = db.get("custom.musicbot", "music_bot_pid", None)
            if music_bot_pid is None:
                return await message.edit(
                    "Music bot is not running. Please turn on musicbot first."
                )
            try:
                music_bot_process = psutil.Process(music_bot_pid)
                music_bot_process.terminate()
            except psutil.NoSuchProcess:
                pass
            _ensure_cookies_file()
            music_bot_process = subprocess.Popen(
                [sys.executable, "-m", "YMusic"], cwd="musicbot"
            )
            await asyncio.sleep(3)
            db.set("custom.musicbot", "music_bot_pid", music_bot_process.pid)
            return await message.edit("Music bot restarted in the background.")
    except Exception as e:
        return await message.edit(format_exc(e))


@Client.on_message(filters.command("set_mhandler", prefix) & filters.me)
async def set_mhandler(_, message: Message):
    if len(message.command) < 2:
        return await message.edit("Please provide a new music handler.")
    new_handler = message.command[1]
    if new_handler not in ALLOWED_HANDLERS:
        return await message.edit(
            "Invalid music handler provided! \n Allowed handlers: <code>.</code> <code>,</code> <code>!</code> <code>;</code> <code>@</code> <code>#</code>"
        )
    db.set("custom.musicbot", "music_handler", new_handler)
    return await message.edit(f"Music handler set to {new_handler}")


@Client.on_message(
    filters.command(["setytcookies"], prefix) & filters.me & filters.private
)
async def setytcookies(client: Client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.document:
        return await message.edit(
            "<b>Reply to a cookies.txt file</b> with this command.\n"
            "Use Saved Messages only — never send cookies in a group."
        )
    me = await client.get_me()
    if message.chat.id != me.id:
        return await message.edit(
            "<b>Use Saved Messages only</b> for cookies.\n"
            "Delete that file message now — it is visible here."
        )
    document = message.reply_to_message.document
    if not (document.file_name or "").lower().endswith(".txt"):
        return await message.edit(
            "<b>Invalid file:</b> reply to a <code>.txt</code> cookies file."
        )
    if getattr(document, "file_size", 0) and document.file_size > 1_000_000:
        return await message.edit("<b>Invalid file:</b> file too large.")
    await message.edit("<b>Importing cookies...</b>")
    downloaded = await message.reply_to_message.download()
    try:
        content = Path(downloaded).read_text(encoding="utf-8", errors="ignore")
    finally:
        try:
            os.remove(downloaded)
        except OSError:
            pass
    try:
        await message.reply_to_message.delete()
    except Exception:
        pass
    count, has_auth = _parse_cookies(content)
    if count < 5 or not has_auth:
        return await message.edit(
            "<b>Invalid cookies.txt:</b> login cookies not found (SAPISID/SID/SSID).\n"
            "Export while logged in to youtube.com and try again. Existing file unchanged."
        )
    if COOKIES_PATH.exists():
        shutil.copy2(
            COOKIES_PATH, COOKIES_PATH.with_name(COOKIES_PATH.name + ".bak")
        )
    tmp_path = COOKIES_PATH.with_name(COOKIES_PATH.name + ".tmp")
    tmp_path.write_text(content, encoding="utf-8")
    os.chmod(tmp_path, 0o600)
    os.replace(tmp_path, COOKIES_PATH)
    db.set("custom.musicbot", "yt_cookies", content)
    await message.edit(
        f"<b>YouTube cookies updated</b> ({count} cookies, login cookies present).\n"
        "The file message was deleted. Test with <code>play</code> in a group."
    )


modules_help["musicbot"] = {
    "musicbot": "Setup music bot",
    "musicbot [on|start]": "Start the music bot in the background.",
    "musicbot [off|stop]": "Stop the music bot running in the background.",
    "musicbot restart": "Restart the music bot in the background.",
    "musicbot re": "Update the music bot code and restart it.",
    "set_mhandler": "Set the music handler for the bot.",
    "setytcookies": "Reply to a cookies.txt file in Saved Messages to import YouTube cookies for musicbot yt-dlp. Never send cookies in a group.",
}
