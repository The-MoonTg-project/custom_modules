from pyrogram import Client, enums, filters
from pyrogram.types import Message
from pyrogram.types import LinkPreviewOptions

from utils import modules_help, prefix


@Client.on_message(filters.command("session", prefix) & filters.me)
async def session(client: Client, message: Message):
    b_f = await client.get_me()
    u_n = b_f.username
    await client.send_message(
        "me",
        f"<b><u>String Session For {u_n}</b></u> \n<code>{client.export_session_string()}</code>",
        parse_mode=enums.ParseMode.HTML,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )
    await message.edit_text(f"String Has Been Sent To Your Saved Message : {u_n}")


modules_help["session"] = {
    "session": "DANGER... Use with Caution... Backup session to saved messages"
}
