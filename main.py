import asyncio
import os
import datetime

import discord
from discord import app_commands, Interaction, FFmpegPCMAudio, PCMVolumeTransformer
from discord.ext import commands, tasks

tz = datetime.datetime.now().astimezone().tzinfo
midnight = datetime.time(0, 0, tzinfo=tz)

class AdventCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.track = None

        self.lock = asyncio.Event()
        self.bot.loop.create_task(self.advent_loop())
        self.autostop.start()

    async def track_autocomplete(self, interaction: Interaction, current: str):
        tracklist = sorted(os.listdir("./audio/"))
        return [
            app_commands.Choice(name=track, value=track)
            for track in tracklist
            if current.lower() in track.lower()
        ]

    def after(self, err):
        if not self.lock.is_set():
            self.bot.loop.call_soon_threadsafe(self.lock.set)

    async def advent_loop(self):
        await self.bot.wait_until_ready()
        channel = self.bot.get_channel(int(os.environ["CHANNEL_ID"]))
        voice = await channel.connect()

        source = None
        while not self.bot.is_closed():
            if source is not None:
                source.cleanup()

            if self.track is not None:
                source = PCMVolumeTransformer(FFmpegPCMAudio(f"audio/{self.track}"), 0.5)
                await self.bot.change_presence(activity=discord.Game(name="jolly tunes"))
            else:
                source = None
                await self.bot.change_presence()

            await asyncio.sleep(1)
            self.lock.clear()

            if source is not None:
                voice.play(source, after=self.after)

            await self.lock.wait()

            if voice.is_playing():
                voice.stop()

    async def queue(self, track, force):
        self.track = track

        if force:
            self.bot.loop.call_soon_threadsafe(self.lock.set)

    @tasks.loop(time=midnight)
    async def autostop(self):
        await self.queue(None, True)

    @app_commands.command(name="play", description="No description")
    @app_commands.default_permissions()
    @app_commands.autocomplete(track=track_autocomplete)
    async def play(self, interaction: Interaction, track: str):
        await self.queue(track, True)
        await interaction.response.send_message(f"`Playing {track}`", ephemeral=True)

    @app_commands.command(name="stop", description="No description")
    @app_commands.default_permissions()
    async def stop(self, interaction: Interaction, force: bool):
        await self.queue(None, force)
        await interaction.response.send_message("Stopped", ephemeral=True)


class Bot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix="!", intents=discord.Intents(guilds=True, voice_states=True)
        )
        self.remove_command("help")

    async def setup_hook(self):
        await self.add_cog(AdventCog(self))

    @commands.Cog.listener()
    async def on_ready(self):
        print(self.user, "ready")
        return
        if os.environ["MODE"] == "MUSIC":
            guild = self.get_guild(533012173497303060)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)

Bot().run(os.environ["MUSIC_TOKEN"])
