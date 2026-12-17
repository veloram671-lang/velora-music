import os, json, asyncio
import 【entity-discord¦canonical_name=discord】
from 【entity-discord¦canonical_name=discord】 import app_commands
from 【entity-discord¦canonical_name=discord】.ext import commands
import wavelink

TOKEN = os.getenv("TOKEN") or os.getenv("DISCORD_TOKEN")

intents = 【entity-discord¦canonical_name=discord】.Intents.default()
intents.message_content = True
intents.members = True
intents.voice_states = True
bot = commands.Bot(command_prefix="/", intents=intents)

# Lavalink nodes - like Pixie / Hydra use. Bot only sends "play this", Lavalink fetches + streams.
# No cookies, no yt-dlp, no ffmpeg, no download needed.
NODES = [
    {"host": "lavalink.cloudewave.in", "port": 2336, "password": "cloudewave.in", "identifier": "cloud", "secure": False},
    {"host": "lavalink.oops.wtf", "port": 2000, "password": "oops.wtf", "identifier": "oops", "secure": False},
    {"host": "lavalink.nazha.online", "port": 443, "password": "nazhafreelava", "identifier": "main", "secure": True},
]

playlists = {}
favourites = {}
def load_file(n):
    try:
        with open(n, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: return {}
def save_file(n, d):
    try:
        with open(n, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception: pass
playlists = load_file("playlists.json")
favourites = load_file("favourites.json")

async def get_player(interaction):
    vc = interaction.guild.voice_client
    if isinstance(vc, wavelink.Player):
        return vc
    if not interaction.user.voice or not interaction.user.voice.channel:
        return None
    return await interaction.user.voice.channel.connect(cls=wavelink.Player)

def card(track, status):
    e = discord.Embed(title="VELORA MUSIC", description=f"**{track.title}**\n{status}", color=0x1A1A1A)
    if getattr(track, "artwork", None):
        e.set_thumbnail(url=track.artwork)
    e.set_footer(text="EUPHORIA SOCIETY")
    return e

async def _connect_lavalink():
    print("Lavalink: trying nodes...")
    try:
        nodes = [wavelink.Node(uri=f"{'wss' if n['secure'] else 'ws'}://{n['host']}:{n['port']}", password=n["password"], identifier=n["identifier"]) for n in NODES]
        await wavelink.Pool.connect(client=bot, nodes=nodes)
        print("Lavalink: Pool.connect returned")
    except Exception as e:
        print("Lavalink pool error:", e)

@bot.event
async def on_ready():
    print(f"VELORA MUSIC online as {bot.user}")
    asyncio.create_task(_connect_lavalink())
    try:
        await bot.tree.sync()
        print("Slash commands synced")
    except Exception as e:
        print("Sync error:", e)

@bot.event
async def on_wavelink_node_ready(payload: wavelink.NodeReadyEventPayload):
    print(f"LAVALINK CONNECTED: {payload.node.identifier} - {payload.node.uri}")

@bot.event
async def on_wavelink_node_disconnected(payload: wavelink.NodeDisconnectedEventPayload):
    print(f"LAVALINK DISCONNECTED: {payload.node.identifier} - reason: {payload.reason}")

@bot.event
async def on_wavelink_node_closed(payload: wavelink.NodeClosedEventPayload):
    print(f"LAVALINK CLOSED: {payload.node.identifier} - reason: {payload.reason}")

@bot.event
async def on_wavelink_track_end(payload: wavelink.TrackEndEventPayload):
    player = payload.player
    if player and player.queue:
        try:
            nxt = player.queue.get()
            await player.play(nxt)
        except Exception as e:
            print("Queue next error:", e)

@bot.tree.command(name="join", description="Join your voice channel")
async def join_slash(interaction: discord.Interaction):
    await interaction.response.defer()
    p = await get_player(interaction)
    if not p:
        await interaction.followup.send("Join a VC first, then use /join.")
        return
    await interaction.followup.send("Joined VC. Use /play to play a song.")

@bot.tree.command(name="leave", description="Leave voice channel")
async def leave_slash(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc:
        await vc.disconnect()
    await interaction.response.send_message("Left VC.")

@bot.tree.command(name="play", description="Play a song - name, YouTube, Spotify, SoundCloud link")
@app_commands.describe(query="Song name or any link")
async def play_slash(interaction: discord.Interaction, query: str):
    await interaction.response.defer()
    player = await get_player(interaction)
    if not player:
        await interaction.followup.send("Join a VC first, then use /join.")
        return
    try:
        tracks = await wavelink.Playable.search(query)
    except Exception as e:
        await interaction.followup.send(f"Search failed: {e}")
        return
    if not tracks:
        await interaction.followup.send("Song not found. Try another name or link.")
        return
    if isinstance(tracks, wavelink.Playlist):
        items = list(tracks.tracks)
    else:
        items = [tracks[0]] if not isinstance(tracks, list) else tracks[:1]
    if player.playing or player.paused:
        for t in items:
            player.queue.put(t)
        await interaction.followup.send(f"Added to queue: **{items[0].title}**" + (f" + {len(items)-1} more" if len(items) > 1 else ""), embed=card(items[0], "Added to Queue"))
        return
    first = items[0]
    for t in items[1:]:
        player.queue.put(t)
    await player.play(first)
    await interaction.followup.send(embed=card(first, "Now Playing"))

@bot.tree.command(name="skip", description="Skip current song")
async def skip_slash(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if isinstance(player, wavelink.Player) and (player.playing or player.paused):
        await player.skip()
        await interaction.response.send_message("Skipped.")
    else:
        await interaction.response.send_message("Nothing is playing.")

@bot.tree.command(name="pause", description="Pause song")
async def pause_slash(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if isinstance(player, wavelink.Player) and player.playing:
        await player.pause(True)
        await interaction.response.send_message("Paused.")
    else:
        await interaction.response.send_message("Nothing is playing.")

@bot.tree.command(name="resume", description="Resume song")
async def resume_slash(interaction: 【entity-discord¦canonical_name=discord】.Interaction):
    player = interaction.guild.voice_client
    if isinstance(player, wavelink.Player) and player.paused:
        await player.pause(False)
        await interaction.response.send_message("Resumed.")
    else:
        await interaction.response.send_message("Nothing is paused.")

@bot.tree.command(name="stop", description="Stop and clear queue")
async def stop_slash(interaction: 【entity-discord¦canonical_name=discord】.Interaction):
    player = interaction.guild.voice_client
    if isinstance(player, wavelink.Player):
        player.queue.clear()
        await player.stop()
    await interaction.response.send_message("Stopped and cleared queue.")

@bot.tree.command(name="queue", description="Show queue")
async def queue_slash(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player) or player.queue.is_empty:
        await interaction.response.send_message("Queue is empty.")
        return
    text = "\n".join([f"{i+1}. {t.title}" for i, t in enumerate(list(player.queue)[:10])])
    await interaction.response.send_message(f"**Queue:**\n{text}")

@bot.tree.command(name="fav", description="Add song to your favourites")
@app_commands.describe(query="Song name or link")
async def fav_slash(interaction: 【entity-discord¦canonical_name=discord】.Interaction, query: str):
    await interaction.response.defer()
    uid = str(interaction.user.id)
    try:
        tracks = await wavelink.Playable.search(query)
    except Exception as e:
        await interaction.followup.send(f"Song not found: {e}")
        return
    if not tracks:
        await interaction.followup.send("Song not found.")
        return
    t = tracks[0] if not isinstance(tracks, wavelink.Playlist) else tracks.tracks[0]
    favourites.setdefault(uid, []).append({"title": t.title, "url": t.uri})
    save_file("favourites.json", favourites)
    await interaction.followup.send(f"Added to favourites: **{t.title}**")

@bot.tree.command(name="new", description="Create a playlist")
@app_commands.describe(name="Playlist name")
async def new_slash(interaction: discord.Interaction, name: str):
    uid = str(interaction.user.id)
    playlists.setdefault(uid, {})
    if name in playlists[uid]:
        await interaction.response.send_message("This playlist already exists.")
        return
    playlists[uid][name] = []
    save_file("playlists.json", playlists)
    await interaction.response.send_message(f"Playlist created: **{name}**")

@bot.tree.command(name="add", description="Add song to playlist")
@app_commands.describe(playlist="Playlist name", query="Song name or link")
async def add_slash(interaction: discord.Interaction, playlist: str, query: str):
    await interaction.response.defer()
    uid = str(interaction.user.id)
    if uid not in playlists or playlist not in playlists[uid]:
        await interaction.followup.send("Create a playlist first with /new.")
        return
    playlists[uid][playlist].append(query)
    save_file("playlists.json", playlists)
    await interaction.followup.send(f"Added to **{playlist}**: {query}")

@bot.tree.command(name="myplaylists", description="Show your playlists")
async def myplaylists_slash(interaction: discord.Interaction):
    uid = str(interaction.user.id)
    data = playlists.get(uid, {})
    if not data:
        await interaction.response.send_message("You have no playlists. Create one with /new.")
        return
    text = "\n".join([f"**{k}** - {len(v)} songs" for k, v in data.items()])
    await interaction.response.send_message(text)

@bot.tree.command(name="playplaylist", description="Play your playlist")
@app_commands.describe(name="Playlist name")
async def playplaylist_slash(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    uid = str(interaction.user.id)
    data = playlists.get(uid, {}).get(name)
    if not data:
        await interaction.followup.send("Playlist not found.")
        return
    player = await get_player(interaction)
    if not player:
        await interaction.followup.send("Join a VC first.")
        return
    for q in data:
        try:
            tracks = await wavelink.Playable.search(q)
            if not tracks:
                continue
            t = tracks[0] if not isinstance(tracks, wavelink.Playlist) else tracks.tracks[0]
            if player.playing or player.paused or not player.queue.is_empty:
                player.queue.put(t)
            else:
                await player.play(t)
        except Exception:
            continue
    await interaction.followup.send(f"Playing playlist **{name}** - {len(data)} songs.")

@bot.tree.command(name="lavalink", description="Check Lavalink status")
async def lavalink_slash(interaction: discord.Interaction):
    nodes = list(wavelink.Pool.nodes.values()) if hasattr(wavelink.Pool, "nodes") else []
    if not nodes:
        await interaction.response.send_message("Lavalink: no nodes yet, still connecting... wait 10 sec and try again.")
        return
    text = "\n".join([f"{n.identifier} - {n.uri} - {n.status}" for n in nodes])
    await interaction.response.send_message(f"**Lavalink nodes:**\n{text}")

if __name__ == "__main__":
    bot.run(TOKEN)
