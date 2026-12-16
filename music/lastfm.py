# TODO
# WARNING! IT COMMENTED FULLY SINCE INSTALL PACKAGES FROM THIS MODULE WILL
# BROKE ALL FUCKING Moon, NOT JUST THIS MODULE
# THIS MODULE IS INCOMPATIBLE WITH LAST Moon VERSION
# SINCE IT USE OUTDATED PACKAGE WITH BROKEN DEPENDENCIES
# IT NEEDS TO BE REWRITED
import aiohttp
from pyrogram import Client, filters
from pyrogram.types import Document, Message
from pyrogram.types import LinkPreviewOptions
from pyrogram.types import ReplyParameters
from utils.db import db
from utils.scripts import format_exc, import_library

from utils import modules_help, prefix

pylast = import_library("pylast")
import textwrap

import pylast


def auth_required(function):
    async def wrapped(client: Client, message: Message):
        if db.get("custom.lastfm", "session_key", None) is None:
            await message.edit(
                f"<b>⚠️To use this module auth is required\n"
                f"ℹ️Run <code>{prefix}lfauth</code> to authorize.</b>"
            )
        else:
            return await function(client, message)

    return wrapped


@Client.on_message(filters.command("lfauth", prefix) & filters.me)
async def lfauth(client: Client, message: Message):
    sg = pylast.SessionKeyGenerator(
        pylast.LastFMNetwork(
            api_key="a36b285105b787164c0fa2a053713564",
            api_secret="17595264a10181404441bc52302eea32",
        )
    )
    url = sg.get_web_auth_url()
    token = sg.web_auth_tokens[url]
    await message.edit(
        f"<b>ℹ️Go to {url} and grant access.\n"
        f"After this, run <code>{prefix}lfconfirm</code> command</b>",
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )
    db.set("custom.lastfm", "request_url", url)
    db.set("custom.lastfm", "request_token", token)


@Client.on_message(filters.command("lfconfirm", prefix) & filters.me)
async def lfconfirmauth(client: Client, message: Message):
    sg = pylast.SessionKeyGenerator(
        pylast.LastFMNetwork(
            api_key="a36b285105b787164c0fa2a053713564",
            api_secret="17595264a10181404441bc52302eea32",
        )
    )
    try:
        session_key, username = sg.get_web_auth_session_key_username(
            db.get("custom.lastfm", "request_url", "null"),
            db.get("custom.lastfm", "request_token", "null"),
        )
        db.set("custom.lastfm", "session_key", session_key)
        db.set("custom.lastfm", "username", username)
        db.remove("custom.lastfm", "request_url")
        db.remove("custom.lastfm", "request_token")
    except Exception as e:
        await message.edit(
            "<b>⚠️Something went wrong.\nInfo about error: </b>"
            f"<code>{format_exc(e)}</code></b>",
        )
        return
    await message.edit("<b>✅Authorized.</b>")


@Client.on_message(filters.command("lfnow", prefix) & filters.me)
@auth_required
async def example_edit(client: Client, message: Message):
    nw = pylast.LastFMNetwork(
        api_key="a36b285105b787164c0fa2a053713564",
        api_secret="17595264a10181404441bc52302eea32",
        session_key=db.get("custom.lastfm", "session_key"),
        username=db.get("custom.lastfm", "username"),
    )
    if len(message.text.split()) > 1:
        try:
            track = nw.get_user(message.text.split()[1]).get_now_playing()
        except:
            await message.edit("<b>User not found.</b>")
            return
        if track is None:
            try:
                track = (
                    nw.get_user(message.text.split()[1]).get_recent_tracks(1)[0].track
                )
            except:
                await message.edit("<b>Nothing is playing.</b>")
                return
    else:
        track = nw.get_user(db.get("custom.lastfm", "username")).get_now_playing()
        if track is None:
            try:
                track = (
                    nw.get_user(db.get("custom.lastfm", "username"))
                    .get_recent_tracks(1)[0]
                    .track
                )
            except:
                await message.edit("<b>Nothing is playing.</b>")
                return
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"https://itunes.apple.com/search?term={track}&country=RU&entity=song&limit=1"
            ) as resp:
                itunes_data = await resp.json()
        link = f"https://song.link/i/{itunes_data['results'][0]['trackId']}"
    except Exception:
        link = "#"

    res = textwrap.dedent(
        f"""
            <b>🎶 Now playing: <i><a href="{link}">{track}</a></i></b>
        """
    )
    try:
        for r in (await client.get_inline_bot_results("vkm4bot", str(track)))[
            "results"
        ]:
            if r["type"] == "audio":
                await client.send_cached_media(
                    message.chat.id,
                    Document._parse(client, r["document"], "audio")["file_id"],
                    res,
                    reply_parameters=ReplyParameters(message_id=(
                        message.reply_to_message.id
                        if message.reply_to_message is not None
                        else None
                    )),
                )
                await message.delete()
                return
    except:
        pass
    try:
        for r in (await client.get_inline_bot_results("spotifysavebot", str(track)))[
            "results"
        ]:
            if r["type"] == "audio":
                await client.send_cached_media(
                    message.chat.id,
                    Document._parse(client, r["document"], "audio")["file_id"],
                    res,
                    reply_parameters=ReplyParameters(message_id=(
                        message.reply_to_message.id
                        if message.reply_to_message is not None
                        else None
                    )),
                )
                await message.delete()
                return
    except:
        pass
    try:
        for r in (await client.get_inline_bot_results("lybot", str(track)))["results"]:
            if r["type"] == "audio":
                await client.send_cached_media(
                    message.chat.id,
                    Document._parse(client, r["document"], "audio")["file_id"],
                    res,
                    reply_parameters=ReplyParameters(message_id=(
                        message.reply_to_message.id
                        if message.reply_to_message is not None
                        else None
                    )),
                )
                await message.delete()
                return
    except:
        pass
    res += "\n<b>ℹ️Song not found.</b>"
    await message.edit(res, link_preview_options=LinkPreviewOptions(is_disabled=True))


modules_help["lastfm"] = {
    "lfnow [username]": "Show now playing track using last.fm",
    "lfauth": "Auth last.fm account",
}
