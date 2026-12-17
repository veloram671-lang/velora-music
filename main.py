# ============================================================
# VELORA MUSIC - FINAL SLASH VERSION
# No Prefix - Only Slash Commands
# /join /play /skip /queue /leave /pause /stop /fav
# /new /add /playplaylist /myplaylists
# YouTube + 【entity-Spotify¦canonical_name=Spotify】 Link + Song Name
# Voice Quality: 128k Clean Audio
# ============================================================

import 【entity-discord¦canonical_name=discord】
from 【entity-discord¦canonical_name=discord】 import app_commands
from 【entity-discord¦canonical_name=discord】.ext import commands
import os
import json
import re
import time
import asyncio
import base64
import yt_dlp
import aiohttp

# ---------- CONFIG ----------
TOKEN = os.getenv("TOKEN")
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

# ---------- INTENTS ----------
intents = 【entity-discord¦canonical_name=discord】.Intents.default()
intents.members = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# ---------- DATA SAVE ----------
def load_file(name):
    if os.path.exists(name):
        try:
            with open(name, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_file(name, data):
    with open(name, "w") as f:
        json.dump(data, f, indent=2)

playlists = load_file("playlists.json")
favourites = load_file("favourites.json")
queues = {}
last_channel = {}

# ---------- YT-DLP SETTINGS ----------
ytdl_opts = {
    "format": "bestaudio/best",
    "quiet": True,
    "noplaylist": True,
    "default_search": "ytsearch1",
    "extract_flat": False,
    "no_warnings": True,
    "nocheckcertificate": True,
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "extractor_args": {"youtube": {"player_client": ["android", "web"]}},
}

# ---------- 【entity-SPOTIFY¦canonical_name=Spotify】 ----------
_spotify_token = None
_spotify_token_expire = 0

async def get_spotify_token():
    global _spotify_token, _spotify_token_expire
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        return None
    if _spotify_token and time.time() < _spotify_token_expire - 60:
        return _spotify_token
    auth = base64.b64encode(f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_CLIENT_SECRET}".encode()).decode()
    headers = {"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"}
    data = {"grant_type": "client_credentials"}
    try:
        async with aiohttp.ClientSession() as s:
            async with s.post("https://accounts.spotify.com/api/token", headers=headers, data=data, timeout=10) as r:
                j = await r.json()
                _spotify_token = j.get("access_token")
                _spotify_token_expire = time.time() + j.get("expires_in", 3600)
                return _spotify_token
    except Exception as e:
        print("【entity-Spotify¦canonical_name=Spotify】 Token Error:", e)
        return None

async def resolve_spotify_track(url):
    m = re.search(r"track/([A-Za-z0-9]+)", url)
    if not m:
        return None
    track_id = m.group(1)
    token = await get_spotify_token()
    if not token:
        return None
    headers = {"Authorization": f"Bearer {token}"}
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(f"https://api.spotify.com/v1/tracks/{track_id}", headers=headers, timeout=10) as r:
                if r.status != 200:
                    return None
                j = await r.json()
                artists = ", ".join([a["name"] for a in j.get("artists", [])])
                title = j.get("name", "")
                if artists and title:
                    return f"{artists} - {title}"
                return title
    except Exception as e:
        print("Spotify Track Error:", e)
        return None

async def resolve_input_to_search(query):
    query = query.strip()
    if "open.spotify.com/track" in query:
        name = await resolve_spotify_track(query)
        if name:
            return name, "【entity-spotify¦canonical_name=Spotify】"
        return query, "spotify_failed"
    return query, "normal"

# ---------- READY ----------
@bot.event
async def on_ready():
    try:
        await tree.sync()
        print(f"Slash commands synced for {bot.user}")
    except Exception as e:
        print("Sync Error:", e)
    print(f"VELORA MUSIC online as {bot.user}")
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.listening, name="/play song"))

# ---------- UI ----------
def make_now_playing_embed(title, thumb, vc_name, duration, requester, queue_left, source_label=""):
    e = 【entity-discord¦canonical_name=discord】.Embed(title="Now Playing", description=f"**{title}**", color=0x2B2D31)
    if thumb:
        e.set_thumbnail(url=thumb)
    e.add_field(name="VC", value=vc_name, inline=True)
    e.add_field(name="Duration", value=duration, inline=True)
    e.add_field(name="Requested By", value=requester, inline=True)
    if source_label:
        e.add_field(name="Source", value=source_label, inline=True)
    e.set_footer(text=f"VELORA MUSIC • 【entity-EUPHORIA¦canonical_name=EUPHORIA】 • Queue: {queue_left} left")
    return e

class MusicButtons(【entity-discord¦canonical_name=discord】.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.current_song = "Unknown"

    @【entity-discord¦canonical_name=discord】.ui.button(label="Skip", style=【entity-discord¦canonical_name=discord】.ButtonStyle.primary, emoji="⏭")
    async def skip_btn(self, interaction: 【entity-discord¦canonical_name=discord】.Interaction, button: 【entity-discord¦canonical_name=discord】.ui.Button):
        vc = interaction.guild.voice_client
        if vc and vc.is_playing():
            vc.stop()
            await interaction.response.send_message("Skipped!", ephemeral=True)
        else:
            await interaction.response.send_message("Nothing is playing!", ephemeral=True)

    @discord.ui.button(label="Favourite", style=discord.ButtonStyle.secondary, emoji="❤️")
    async def fav_btn(self, interaction: 【entity-discord¦canonical_name=discord】.Interaction, button: 【entity-discord¦canonical_name=discord】.ui.Button):
        uid = str(interaction.user.id)
        if uid not in favourites:
            favourites[uid] = []
        if self.current_song not in favourites[uid]:
            favourites[uid].append(self.current_song)
            save_file("favourites.json", favourites)
            await interaction.response.send_message("Added to your Favourites!", ephemeral=True)
        else:
            await interaction.response.send_message("Already in Favourites!", ephemeral=True)

    @discord.ui.button(label="Pause", style=discord.ButtonStyle.secondary, emoji="⏸")
    async def pause_btn(self, interaction: discord.Interaction, button: 【entity-discord¦canonical_name=discord】.ui.Button):
        vc = interaction.guild.voice_client
        if vc and vc.is_playing():
            vc.pause()
            await interaction.response.send_message("Paused!", ephemeral=True)
        elif vc and vc.is_paused():
            vc.resume()
            await interaction.response.send_message("Resumed!", ephemeral=True)
        else:
            await interaction.response.send_message("Nothing is playing!", ephemeral=True)

    @discord.ui.button(label="Stop", style=discord.ButtonStyle.secondary, emoji="⏹")
    async def stop_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        vc = interaction.guild.voice_client
        if vc:
            if interaction.guild.id in queues:
                queues[interaction.guild.id] = []
            await vc.disconnect()
            await interaction.response.send_message("Stopped!", ephemeral=True)

# ---------- CORE MUSIC ----------
async def play_song(interaction, song_name, source_label=""):
    guild = interaction.guild
    vc = guild.voice_client
    if not vc:
        return
    last_channel[guild.id] = interaction.channel
    search_query, kind = await resolve_input_to_search(song_name)
    if kind == "spotify_failed":
        await interaction.followup.send("Spotify keys are not set. Add SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in Environment.")
        play_next(guild.id)
        return
    if not search_query.startswith("http"):
        search_query = f"ytsearch1:{search_query}"
    with yt_dlp.YoutubeDL(ytdl_opts) as ydl:
        try:
            info = ydl.extract_info(search_query, download=False)
            if "entries" in info:
                info = info["entries"][0]
            url = info["url"]
            title = info.get("title", "Unknown")
            thumb = info.get("thumbnail", None)
            duration_sec = info.get("duration", 0)
            mins = f"{duration_sec // 60}:{duration_sec % 60:02d}" if duration_sec else "Live"
        except Exception as e:
            print("YT Error:", e)
            await interaction.followup.send(f"Song not found: {song_name}")
            play_next(guild.id)
            return

    def after_play(error):
        play_next(guild.id)

    source = discord.FFmpegPCMAudio(url, before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5", options="-vn -b:a 128k")
    try:
        vc.play(source, after=after_play)
    except Exception as e:
        print("Play Error:", e)
        return
    label = "Spotify" if "open.spotify.com" in song_name else ("YouTube" if "youtube.com" in song_name or "youtu.be" in song_name else "Search")
    if source_label:
        label = source_label
    queue_left = len(queues.get(guild.id, []))
    vc_name = interaction.user.voice.channel.name if interaction.user.voice and interaction.user.voice.channel else "VC"
    embed = make_now_playing_embed(title, thumb, vc_name, mins, interaction.user.mention, queue_left, label)
    view = MusicButtons()
    view.current_song = title
    await interaction.followup.send(embed=embed, view=view)

def play_next(guild_id):
    if guild_id not in queues or len(queues[guild_id]) == 0:
        return
    next_song = queues[guild_id].pop(0)
    guild = bot.get_guild(guild_id)
    channel = last_channel.get(guild_id)
    if not guild or not channel:
        return
    async def run_next():
        vc = guild.voice_client
        if not vc:
            return
        search_query, kind = await resolve_input_to_search(next_song)
        if kind == "spotify_failed":
            return
        if not search_query.startswith("http"):
            search_query = f"ytsearch1:{search_query}"
        with yt_dlp.YoutubeDL(ytdl_opts) as ydl:
            try:
                info = ydl.extract_info(search_query, download=False)
                if "entries" in info:
                    info = info["entries"][0]
                url = info["url"]
                title = info.get("title", "Unknown")
                thumb = info.get("thumbnail", None)
                duration_sec = info.get("duration", 0)
                mins = f"{duration_sec // 60}:{duration_sec % 60:02d}" if duration_sec else "Live"
            except Exception as e:
                print("YT Error:", e)
                return
        def after_play(error):
            play_next(guild_id)
        source = 【entity-discord¦canonical_name=discord】.FFmpegPCMAudio(url, before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5", options="-vn -b:a 128k")
        try:
            vc.play(source, after=after_play)
        except Exception as e:
            print("Play Error:", e)
            return
        embed = make_now_playing_embed(title, thumb, "VC", mins, "Playlist / Queue", len(queues.get(guild_id, [])), "Queue")
        view = MusicButtons()
        view.current_song = title
        await channel.send(embed=embed, view=view)
    asyncio.run_coroutine_threadsafe(run_next(), bot.loop)

async def ensure_vc(interaction):
    if not interaction.user.voice or not interaction.user.voice.channel:
        return None
    vc = interaction.guild.voice_client
    if not vc:
        vc = await interaction.user.voice.channel.connect()
    elif vc.channel != interaction.user.voice.channel:
        await vc.move_to(interaction.user.voice.channel)
    return vc

# ---------- SLASH COMMANDS - MUSIC ----------
@tree.command(name="join", description="Join your VC")
async def join_slash(interaction: discord.Interaction):
    vc = await ensure_vc(interaction)
    if not vc:
        await interaction.response.send_message("Join a VC first!", ephemeral=True)
        return
    await interaction.response.send_message(f"Joined **{interaction.user.voice.channel.name}**")

@tree.command(name="leave", description="Leave VC")
async def leave_slash(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc:
        if interaction.guild.id in queues:
            queues[interaction.guild.id] = []
        await vc.disconnect()
        await interaction.response.send_message("Left VC. See you soon.")
    else:
        await interaction.response.send_message("Not in any VC!", ephemeral=True)

@tree.command(name="play", description="Play a song by name, YouTube link or Spotify link")
@app_commands.describe(song="Song name or link")
async def play_slash(interaction: discord.Interaction, song: str):
    await interaction.response.defer()
    vc = await ensure_vc(interaction)
    if not vc:
        await interaction.followup.send("Join a VC first! Or use /join")
        return
    gid = interaction.guild.id
    if gid not in queues:
        queues[gid] = []
    if vc.is_playing() or vc.is_paused():
        queues[gid].append(song)
        e = discord.Embed(title="Added to Queue", description=f"**{song}**", color=0x2B2D31)
        e.add_field(name="Position", value=f"#{len(queues[gid])} in queue", inline=True)
        e.add_field(name="Added By", value=interaction.user.mention, inline=True)
        await interaction.followup.send(embed=e)
        return
    await play_song(interaction, song)

@tree.command(name="skip", description="Skip current song")
async def skip_slash(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_playing():
        vc.stop()
        await interaction.response.send_message("Skipped! Next song playing...")
    else:
        await interaction.response.send_message("Nothing is playing!", ephemeral=True)

@tree.command(name="pause", description="Pause or Resume")
async def pause_slash(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_playing():
        vc.pause()
        await interaction.response.send_message("Paused!")
    elif vc and vc.is_paused():
        vc.resume()
        await interaction.response.send_message("Resumed!")
    else:
        await interaction.response.send_message("Nothing is playing!", ephemeral=True)

@tree.command(name="stop", description="Stop and leave VC")
async def stop_slash(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc:
        if interaction.guild.id in queues:
            queues[interaction.guild.id] = []
        await vc.disconnect()
        await interaction.response.send_message("Stopped!")
    else:
        await interaction.response.send_message("Not in any VC!", ephemeral=True)

@tree.command(name="queue", description="Show queue")
async def queue_slash(interaction: discord.Interaction):
    q = queues.get(interaction.guild.id, [])
    if not q:
        await interaction.response.send_message("Queue is empty! Add with /play song name", ephemeral=True)
        return
    text = "\n".join([f"`{i+1}`  {s}" for i, s in enumerate(q[:10])])
    e = discord.Embed(title="Queue", description=text, color=0x2B2D31)
    e.set_footer(text=f"{len(q)} songs in queue")
    await interaction.response.send_message(embed=e)

@tree.command(name="fav", description="Show your favourites")
async def fav_slash(interaction: discord.Interaction):
    songs = favourites.get(str(interaction.user.id), [])
    if not songs:
        await interaction.response.send_message("No favourites yet! Play a song and press Favourite.", ephemeral=True)
        return
    text = "\n".join([f"`{i+1}`  {s}" for i, s in enumerate(songs[:10])])
    e = discord.Embed(title="Your Favourites", description=text, color=0x2B2D31)
    await interaction.response.send_message(embed=e, ephemeral=True)

# ---------- SLASH COMMANDS - PLAYLIST ----------
@tree.command(name="new", description="Create a private playlist")
@app_commands.describe(name="Playlist name")
async def new_slash(interaction: discord.Interaction, name: str):
    uid = str(interaction.user.id)
    key = name.lower()
    if key in playlists and playlists[key]["owner"] != uid:
        await interaction.response.send_message("This playlist name is taken by someone else.", ephemeral=True)
        return
    if key in playlists:
        await interaction.response.send_message("You already have this playlist!", ephemeral=True)
        return
    playlists[key] = {"owner": uid, "owner_name": interaction.user.display_name, "songs": []}
    save_file("playlists.json", playlists)
    e = discord.Embed(title="Playlist Created", description=f"**{name}**", color=0x2B2D31)
    e.add_field(name="Owner", value=interaction.user.mention, inline=True)
    e.add_field(name="Privacy", value="Only You", inline=True)
    e.add_field(name="Songs", value="0 songs", inline=True)
    e.set_footer(text=f"Add songs: /add playlist:{name} song: song name")
    await interaction.response.send_message(embed=e)

@tree.command(name="add", description="Add a song to your private playlist")
@app_commands.describe(playlist="Playlist name", song="Song name or link")
async def add_slash(interaction: 【entity-discord¦canonical_name=discord】.Interaction, playlist: str, song: str):
    uid = str(interaction.user.id)
    key = playlist.lower()
    if key in playlists and playlists[key]["owner"] != uid:
        await interaction.response.send_message("This playlist is private! It belongs to someone else.", ephemeral=True)
        return
    if key not in playlists:
        await interaction.response.send_message(f"First create it: /new {playlist}", ephemeral=True)
        return
    playlists[key]["songs"].append(song)
    save_file("playlists.json", playlists)
    e = discord.Embed(title="Added to Playlist", description=f"**{song}**", color=0x2B2D31)
    e.add_field(name="Playlist", value=playlist, inline=True)
    e.add_field(name="Total", value=f"{len(playlists[key]['songs'])} songs", inline=True)
    await interaction.response.send_message(embed=e)

@tree.command(name="playplaylist", description="Play your private playlist")
@app_commands.describe(name="Playlist name")
async def playplaylist_slash(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    uid = str(interaction.user.id)
    key = name.lower()
    if key in playlists and playlists[key]["owner"] != uid:
        await interaction.followup.send("This playlist is private! It belongs to someone else.", ephemeral=True)
        return
    if key not in playlists:
        await interaction.followup.send(f"Playlist not found! Create it: /new {name}", ephemeral=True)
        return
    songs = playlists[key]["songs"]
    if not songs:
        await interaction.followup.send(f"Playlist is empty! Add songs: /add playlist:{name} song: song name", ephemeral=True)
        return
    vc = await ensure_vc(interaction)
    if not vc:
        await interaction.followup.send("Join a VC first! Or use /join", ephemeral=True)
        return
    e = discord.Embed(title="Playing Playlist", description=f"**{name}**", color=0x2B2D31)
    e.add_field(name="First Song", value=songs[0], inline=False)
    e.add_field(name="Total", value=f"{len(songs)} songs", inline=True)
    e.add_field(name="Privacy", value="Only You", inline=True)
    await interaction.followup.send(embed=e)
    gid = interaction.guild.id
    if gid not in queues:
        queues[gid] = []
    for s in songs[1:]:
        queues[gid].append(s)
    if vc.is_playing() or vc.is_paused():
        queues[gid].insert(0, songs[0])
        await interaction.followup.send("Playlist added to queue! Current song will finish first.")
        return
    await play_song(interaction, songs[0], source_label="Playlist")

@tree.command(name="myplaylists", description="Show your private playlists")
async def myplaylists_slash(interaction: discord.Interaction):
    uid = str(interaction.user.id)
    my = [name for name, data in playlists.items() if data["owner"] == uid]
    if not my:
        await interaction.response.send_message("You have no playlist yet! Make one: /new chill vibes", ephemeral=True)
        return
    text = "\n".join([f"`{i+1}`  {n}" for i, n in enumerate(my)])
    e = discord.Embed(title="Your Playlists", description=text, color=0x2B2D31)
    e.add_field(name="Total", value=f"{len(my)} playlists", inline=True)
    e.add_field(name="Privacy", value="Only You", inline=True)
    e.set_footer(text="Play: /playplaylist name")
    await interaction.response.send_message(embed=e, ephemeral=True)

@tree.command(name="deleteplaylist", description="Delete your playlist")
@app_commands.describe(name="Playlist name")
async def deleteplaylist_slash(interaction: discord.Interaction, name: str):
    uid = str(interaction.user.id)
    key = name.lower()
    if key in playlists and playlists[key]["owner"] != uid:
        await interaction.response.send_message("This playlist is private!", ephemeral=True)
        return
    if key not in playlists:
        await interaction.response.send_message("Playlist not found!", ephemeral=True)
        return
    del playlists[key]
    save_file("playlists.json", playlists)
    await interaction.response.send_message(f"Deleted playlist **{name}**")

bot.run(TOKEN)
