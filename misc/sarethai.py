#  Moon-Userbot - telegram userbot
#  Copyright (C) 2020-present Moon Userbot Organization
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.

#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.

#  You should have received a copy of the GNU General Public License
#  along with this program.  If not, see <https://www.gnu.org/licenses/>.

import asyncio
import os

import aiohttp
from pyrogram import Client, enums, filters
from pyrogram.types import Message
from pyrogram.types import LinkPreviewOptions
from pyrogram.types import ReplyParameters
from utils.scripts import generate_screenshot, no_prefix, with_reply

from utils import modules_help, prefix

np = no_prefix(prefix)
BASE_URL = "https://api.delirius.store"
GOOGLE_SEARCH_URL = f"{BASE_URL}/search/googlesearch?query="
YOUTUBE_SEARCH_URL = f"{BASE_URL}/search/ytsearch?q="
MOVIE_SEARCH_URL = f"{BASE_URL}/search/movie?query="
search_results = {}


def clean_data(data):
    parts = data.split("$@$")
    return parts[-1] if len(parts) > 1 else data


def format_google_results(results):
    results = results[:15]
    return results, "\n\n".join(
        [
            f"{i + 1}. **[{item['title']}]({item['url']})**\n{item['description']}"
            for i, item in enumerate(results)
        ]
    )


def format_youtube_results(results):
    results = results[:15]
    return results, "\n\n".join(
        [
            f"{i + 1}. **[{item['title']}]({item['url']})**\nPublished by: "
            f"[{item['author']['name']}]({item['author']['url']}) - {item['views']} views - {item['duration']}"
            for i, item in enumerate(results)
        ]
    )


def format_movie_results(results):
    results = results[:15]
    return results, "\n\n".join(
        [
            f"{i + 1}. **{item['title']}** ({item['release_date']})\n"
            f"Rating: {item['vote_average']}/10\nVotes: {item['vote_count']}"
            for i, item in enumerate(results)
        ]
    )


def format_spotify_result(data):
    result = ""
    for item in data[:15]:
        result += f"🎵 **{item['title']}** by {item['artist']}\n"
        result += f"Album: {item['album']}\n"
        result += f"Duration: {item['duration']}\n"
        result += f"Popularity: {item['popularity']}\n"
        result += f"Publish Date: {item['publish']}\n"
        result += f"[Listen on Spotify]({item['url']})\n\n"
    return result


def format_soundcloud_result(data):
    result = ""
    for item in data[:15]:
        result += f"🎵 **{item['title']}**\n"
        result += f"Genre: {item['genre']}\n"
        result += f"Duration: {item['duration'] // 1000 // 60}:{item['duration'] // 1000 % 60}\n"
        result += f"Likes: {item['likes']}\n"
        result += f"Plays: {item['play']}\n"
        result += f"[Listen on SoundCloud]({item['link']})\n\n"
    return result


def format_deezer_result(data):
    result = ""
    for item in data[:15]:
        result += f"🎵 **{item['title']}** by {item['artist']}\n"
        result += f"Duration: {item['duration']}\n"
        result += f"Rank: {item['rank']}\n"
        result += f"[Listen on Deezer]({item['url']})\n\n"
    return result


def format_apple_music_result(data):
    result = ""
    for item in data[:15]:
        title = item.get("title", "Unknown Title")
        artists = item.get("artists", "Unknown Artist")
        music_type = item.get("type", "Unknown Type")
        url = item.get("url", "#")
        result += f"🎵 **{title}** by {artists}\n"
        result += f"Type: {music_type}\n"
        result += f"[Listen on Apple Music]({url})\n\n"
    return result


async def send_screenshot(client, message, url):
    screenshot_data = await generate_screenshot(url)
    if screenshot_data:
        await client.send_photo(
            message.chat.id,
            screenshot_data,
            caption=f"Screenshot of <code>{url}</code>",
            reply_parameters=ReplyParameters(message_id=message.id),
        )
    else:
        await message.reply("Failed to take screenshot.")


async def delete_search_data(client, chat_id, message_id):
    await asyncio.sleep(60)
    for key in ["google", "youtube", "movie"]:
        search_key = f"{chat_id}_{key}"
        if (
            search_key in search_results
            and search_results[search_key]["message_id"] == message_id
        ):
            del search_results[search_key]
            try:
                await client.delete_messages(chat_id, message_id)
            except:
                pass
            break


async def search_music(api_url, format_function, message, query):
    await message.edit("Searching...")
    search_url = f"{api_url}{query}&limit=10"
    async with aiohttp.ClientSession() as session:
        async with session.get(search_url) as resp:
            if resp.status == 200:
                try:
                    data = await resp.json()
                    if isinstance(data, list):
                        result = format_function(data)
                    elif isinstance(data, dict) and "data" in data:
                        result = format_function(data["data"])
                    else:
                        result = "No data found or unexpected format."
                    await message.edit(result, parse_mode=enums.ParseMode.MARKDOWN)
                except (ValueError, KeyError, TypeError) as e:
                    await message.edit(
                        f"An error occurred while processing the data: {str(e)}"
                    )
            else:
                try:
                    err_data = await resp.json()
                    if err_data.get("msg"):
                        await message.edit(err_data["msg"])
                    else:
                        await message.edit("An error occurred, please try again later.")
                except Exception:
                    await message.edit("An error occurred, please try again later.")


@Client.on_message(filters.command(["gsearch"], prefix) & filters.me)
async def google_search(client: Client, message: Message):
    if message.reply_to_message:
        query = message.reply_to_message.text.strip()
    elif len(message.command) > 1:
        query = message.text.split(maxsplit=1)[1]
    else:
        return await message.edit_text(f"{prefix}gsearch <query/reply to query>")
    await message.edit("Searching...")
    search_url = f"{GOOGLE_SEARCH_URL}{query}"
    async with aiohttp.ClientSession() as session:
        async with session.get(search_url) as resp:
            if resp.status == 200:
                data = await resp.json()
                results, formatted_results = format_google_results(data["data"])
                search_message = await message.edit(
                    f"**Google Search Results for:** `{query}`\n\n{formatted_results}",
                    parse_mode=enums.ParseMode.MARKDOWN,
                    link_preview_options=LinkPreviewOptions(is_disabled=True),
                )
                search_key = f"{message.chat.id}_google"
                global search_results
                search_results[search_key] = {
                    "results": results,
                    "message_id": search_message.id,
                }
                google_url = f"https://www.google.com/search?q={query}"
                await send_screenshot(client, message, google_url)
                asyncio.create_task(
                    delete_search_data(client, message.chat.id, search_message.id)
                )
            else:
                await message.edit("An error occurred, please try again later.")


@Client.on_message(filters.command(["ytsearch"], prefix) & filters.me)
async def youtube_search(client: Client, message: Message):
    if message.reply_to_message:
        query = message.reply_to_message.text.strip()
    elif len(message.command) > 1:
        query = message.text.split(maxsplit=1)[1]
    else:
        return await message.edit_text(f"{prefix}ytsearch <query/reply to query>")
    await message.edit("Searching...")
    search_url = f"{YOUTUBE_SEARCH_URL}{query}"
    async with aiohttp.ClientSession() as session:
        async with session.get(search_url) as resp:
            if resp.status == 200:
                data = await resp.json()
                results, formatted_results = format_youtube_results(data["data"])
                search_message = await message.edit(
                    f"**YouTube Search Results for:** `{query}`\n\n{formatted_results}",
                    parse_mode=enums.ParseMode.MARKDOWN,
                    link_preview_options=LinkPreviewOptions(is_disabled=True),
                )
                search_key = f"{message.chat.id}_youtube"
                global search_results
                search_results[search_key] = {
                    "results": results,
                    "message_id": search_message.id,
                }
                youtube_url = f"https://www.youtube.com/results?search_query={query}"
                await send_screenshot(client, message, youtube_url)
                asyncio.create_task(
                    delete_search_data(client, message.chat.id, search_message.id)
                )
            else:
                await message.edit("An error occurred, please try again later.")


@Client.on_message(filters.command(["moviesearch"], prefix) & filters.me)
async def movie_search(client, message: Message):
    if message.reply_to_message:
        query = message.reply_to_message.text.strip()
    elif len(message.command) > 1:
        query = message.text.split(maxsplit=1)[1]
    else:
        return await message.edit_text(f"{prefix}moviesearch <query/reply to query>")
    await message.edit("Searching...")
    search_url = f"{MOVIE_SEARCH_URL}{query}"
    async with aiohttp.ClientSession() as session:
        async with session.get(search_url) as resp:
            if resp.status == 200:
                data = await resp.json()
                results, formatted_results = format_movie_results(data["data"])
                parts = []
                part_length = 4096
                for i in range(0, len(formatted_results), part_length):
                    parts.append(formatted_results[i : i + part_length])
                for part in parts:
                    search_message = await message.reply(
                        f"**Movie Search Results for:** `{query}`\n\n{part}",
                        parse_mode=enums.ParseMode.MARKDOWN,
                        link_preview_options=LinkPreviewOptions(is_disabled=True),
                    )
                search_key = f"{message.chat.id}_movie"
                global search_results
                search_results[search_key] = {
                    "results": results,
                    "message_id": search_message.id,
                }
                asyncio.create_task(
                    delete_search_data(client, message.chat.id, search_message.id)
                )
            else:
                await message.edit("An error occurred, please try again later.")


@Client.on_message(filters.command(["sputify"], prefix) & filters.me)
async def spotify_search(_, message: Message):
    query = (
        message.text.split(maxsplit=1)[1]
        if len(message.command) > 1
        else message.reply_to_message.text
    )
    if not query:
        await message.edit("Usage: spotify <query>")
        return
    await search_music(
        f"{BASE_URL}/search/spotify?q=", format_spotify_result, message, query
    )


@Client.on_message(filters.command(["soundcloud"], prefix) & filters.me)
async def soundcloud_search(_, message: Message):
    query = (
        message.text.split(maxsplit=1)[1]
        if len(message.command) > 1
        else message.reply_to_message.text
    )
    if not query:
        await message.edit("Usage: soundcloud <query>")
        return
    await search_music(
        f"{BASE_URL}/search/soundcloud?q=", format_soundcloud_result, message, query
    )


@Client.on_message(filters.command(["deezer"], prefix) & filters.me)
async def deezer_search(_, message: Message):
    query = (
        message.text.split(maxsplit=1)[1]
        if len(message.command) > 1
        else message.reply_to_message.text
    )
    if not query:
        await message.edit("Usage: deezer <query>")
        return
    await search_music(
        f"{BASE_URL}/search/deezer?q=", format_deezer_result, message, query
    )


@Client.on_message(filters.command(["applemusic"], prefix) & filters.me)
async def applemusic_search(_, message: Message):
    query = (
        message.text.split(maxsplit=1)[1]
        if len(message.command) > 1
        else message.reply_to_message.text
    )
    if not query:
        await message.edit("Usage: applemusic <query>")
        return
    await search_music(
        f"{BASE_URL}/search/applemusic?text=", format_apple_music_result, message, query
    )


@Client.on_message(filters.reply & filters.text & filters.me & np)
async def handle_reply(client: Client, message: Message):
    chat_id = message.chat.id
    search_keys = [f"{chat_id}_google", f"{chat_id}_youtube", f"{chat_id}_movie"]
    for search_key in search_keys:
        if search_key in search_results:
            try:
                if message.reply_to_message.from_user.id != (await client.get_me()).id:
                    return
                index = int(message.text.strip()) - 1
                results = search_results[search_key]["results"]
                search_message_id = search_results[search_key]["message_id"]
                if (
                    message.reply_to_message.id == search_message_id
                    and 0 <= index < len(results)
                ):
                    await message.edit("Please wait...")
                    if search_key.endswith("_movie"):
                        movie = results[index]
                        caption = (
                            f"**{movie['title']}** ({movie['release_date']})\n"
                            f"Original Title: {movie['original_title']}\n"
                            f"Language: {movie['original_language']}\n"
                            f"Overview: {movie['overview']}\n"
                            f"Popularity: {movie['popularity']}\n"
                            f"Rating: {movie['vote_average']}/10\n"
                            f"Votes: {movie['vote_count']}"
                        )
                        if "image" in movie:
                            async with aiohttp.ClientSession() as session:
                                async with session.get(movie["image"]) as resp:
                                    if resp.status == 200:
                                        with open("movie_image.jpg", "wb") as f:
                                            f.write(await resp.read())
                                        await message.reply_photo(
                                            photo="movie_image.jpg",
                                            caption=caption,
                                            parse_mode=enums.ParseMode.MARKDOWN,
                                        )
                                        os.remove("movie_image.jpg")
                                    else:
                                        await message.reply(
                                            caption, parse_mode=enums.ParseMode.MARKDOWN
                                        )
                        else:
                            await message.reply(
                                caption, parse_mode=enums.ParseMode.MARKDOWN
                            )
                    else:
                        url = results[index]["url"]
                        await send_screenshot(client, message, url)
                    await message.delete()
                    return
            except ValueError:
                pass


modules_help["sarethai"] = {
    "sputify [query]*": "Search for songs on Spotify",
    "soundcloud [query]*": "Search for songs on SoundCloud",
    "deezer [query]*": "Search for songs on Deezer",
    "applemusic [query]*": "Search for songs on Apple Music",
    "gsearch [query]*": "Searches Google for the query.",
    "ytsearch [query]*": "Searches YouTube for the query.",
    "moviesearch [query]*": "Searches movies for the query and returns results.",
}
