import discord
from discord.ext import commands
from discord.ui import View, Button
from discord import app_commands
import os
from dotenv import load_dotenv
import random
import json
import ast
import operator
import asyncio

load_dotenv()

DATA_FILE = "panels.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

# --- CONFIG ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = discord.Object(id=1360918930922930246)

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# =========================
# 🔹 ROLE CONFIG
# =========================

ROLE_CONFIG = {
    "colors": [
        ("Red", "❤️", 1361016647091097741), ("Yellow", "💛", 1361016691517296992), ("Blue", "💙", 1361016756587593768),
        ("Green", "💚", 1361016796119040036), ("Brown", "🤎", 1361016881108226048), ("Black", "🖤", 1361016941694812370),
        ("Orange", "🧡", 1361016983411359874), ("Purple", "💜", 1361017023752175756), ("White", "🤍", 1361017111744479302),
        ("Grey", "🩶", 1361017183190122557), ("Pink", "🩷", 1361017237883981834),
    ],
    "continent": [
        ("Africa", "🪶", 1361130981897015428), ("Asia", "💎", 1361130840599298248), ("Australia", "🐢", 1361131158724804799),
        ("Antarctica", "🧊", 1361131240429846608), ("Europe", "🔫", 1361131309229146132),
        ("North America", "💖", 1361131571330941068), ("South America", "💧", 1361131474207768709),
    ],
    "age": [
        ("12 and below", "💙", 1371163599422095420), ("13–18", "💜", 1371163663570042950),
        ("18–24", "💚", 1371163755236560916), ("24–30", "💛", 1371163828460458028), ("30+", "🧡", 1371163895288565851),
    ],
    "pronouns": [
        ("She/Her", "🌸", 1371165573672734731), ("He/Him", "💙", 1371165624897638493),
        ("They/Them", "💚", 1371165702571950181), ("Any Pronouns", "🌈", 1371165788236677150),
        ("Neo Pronouns", "🌟", 1371165871405535353),
    ],
    "games": [
        ("Roblox", "🤍", 1377125006940835850), ("HSR", "💙", 1377125113702383667),
        ("NTE", "❤️", 1377125264160456734), ("WUWA", "💚", 1377125205046071407),
        ("Genshin", "💜", 1377125337116442744),("WWM", "💛", 1497866526798250044),
        ("ZZZ", "🧡", 1497866759674269747),
    ],
    "gender": [
        ("Male", "💙", 1377126724453531780), ("Female", "💜", 1377126769315938314), ("Gay", "💚", 1377126398011117589),
        ("Lesbian", "🧡", 1377126443015999589), ("Pan", "💛", 1377126499089645739), ("Bi", "💜", 1377126608367915110),
        ("Straight", "🤍", 1377126553137319956), ("Undecided", "❤️", 1377126977600884826),
        ("Other", "🧡", 1377126841944641628),
    ],
    "ping": [
        ("Livestream", "🫐", 1381513442762166352),
        ("Announcements", "🌸", 1381513861693309028),
        ("Redeem Code", "🍵", 1381513621435056158),
        ("Suggestions", "🧊", 1381514956985339915),
    ]
}



# =========================
# 🔹 COUNTER BUTTON SYSTEM
# =========================

class CounterButton(Button):
    def __init__(self, emoji, role_id, guild):
        self.role_id = role_id
        self.guild = guild
        self.users = set()

        # 🔍 SCAN MEMBERS WITH ROLE
        role = guild.get_role(role_id)
        count = 0

        if role:
            for member in guild.members:
                if role in member.roles:
                    count += 1
                    self.users.add(member.id)

        self.count = count

        super().__init__(
            label=str(self.count),
            emoji=emoji,
            style=discord.ButtonStyle.secondary,
            custom_id=f"counter_{role_id}"
        )

    async def callback(self, interaction: discord.Interaction):
        member = interaction.user
        role = interaction.guild.get_role(self.role_id)

        if role is None:
            return await interaction.response.defer()

        # 🔁 TOGGLE LOGIC
        if member.id in self.users:
            # REMOVE
            self.users.remove(member.id)
            self.count -= 1

            if role in member.roles:
                await member.remove_roles(role)

        else:
            # ADD
            self.users.add(member.id)
            self.count += 1

            if role not in member.roles:
                await member.add_roles(role)

        # 🧠 Prevent negative count
        if self.count < 0:
            self.count = 0

        # 🔄 Update button label
        self.label = str(self.count)

        # 🔄 Update message silently
        await interaction.response.edit_message(view=self.view)
    
class RoleView(View):
    def __init__(self, roles, guild):
        super().__init__(timeout=None)

        for label, emoji, role_id in roles:
            self.add_item(CounterButton(emoji, role_id, guild))
# =========================
# 🔹 SAFE MATH ENGINE
# =========================

ops = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}

def safe_eval(node):
    if isinstance(node, ast.Constant):
        return node.value
    elif isinstance(node, ast.Num):
        return node.n
    elif isinstance(node, ast.BinOp):
        return ops[type(node.op)](safe_eval(node.left), safe_eval(node.right))
    elif isinstance(node, ast.UnaryOp):
        return ops[type(node.op)](safe_eval(node.operand))
    else:
        raise ValueError("Invalid expression")

def solve_math(expr: str):
    try:
        expr = expr.lower().strip().replace(" ", "").replace("x", "*").replace("÷", "/")
        allowed = set("0123456789+-*/().")
        if not all(c in allowed for c in expr):
            return None
        node = ast.parse(expr, mode="eval").body
        return str(safe_eval(node))
    except:
        return None

# =========================
# 🔹 OFFLINE AI
# =========================

def offline_ai(question: str):
    q = question.lower().strip()

    math_result = solve_math(q)
    if math_result is not None:
        return f"Answer: {math_result}"

    if any(g in q for g in ["hello", "hi", "hey"]):
        return random.choice(["Hello 👋", "Hi there!", "Hey! How can I help you?"])

    if "time" in q:
        return "I can't check real time ⏰"

    if "who is your creator" in q or "who created you" in q:
        return "I was created and developed by Joshua"

    if "who are you" in q:
        return "I'm Bluebelltress AI 🤖"

    if "tiktok" in q:
        return "TikTok: https://www.tiktok.com/@bluebelltress_27"

    if "youtube" in q:
        return "YouTube: https://www.youtube.com/@zyraisha2153"

    if "discord" in q:
        return "Discord: https://discord.gg/xQsHDDh5"

    return "I couldn't understand that 🤖"

# --- HELP UI ---
class HelpView(View):
    def __init__(self, bot):
        super().__init__(timeout=60)
        self.bot = bot

    def get_commands(self):
        return "\n".join(
            [f"**/{c.name}** - {c.description}" for c in self.bot.tree.get_commands()]
        )

    @discord.ui.button(label="Help", style=discord.ButtonStyle.primary)
    async def help_btn(self, interaction: discord.Interaction, button: Button):
        embed = discord.Embed(
            title="🤖 Help Menu",
            description="Use buttons below",
            color=discord.Color.blue()
        )
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Commands", style=discord.ButtonStyle.success)
    async def cmd_btn(self, interaction: discord.Interaction, button: Button):
        embed = discord.Embed(
            title="📜 Commands",
            description=self.get_commands(),
            color=discord.Color.green()
        )
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Info", style=discord.ButtonStyle.blurple)
    async def info_btn(self, interaction: discord.Interaction, button: Button):
        embed = discord.Embed(
            title="ℹ️ Info",
            description="Bluebelltress Bot 🤖\nAI + Math + Fun Commands",
            color=discord.Color.purple()
        )
        await interaction.response.edit_message(embed=embed, view=self)

class EmbedBuilder(View):
    def __init__(self, author: discord.Member):
        super().__init__(timeout=300)
        self.author = author

        # ✅ THIS IS REQUIRED
        self.embed = discord.Embed(
            title="Embed Builder",
            description="Start editing using buttons below",
            color=discord.Color.blurple()
        )

class SendSelectView(View):
    def __init__(self, embed, author):
        super().__init__(timeout=60)
        self.embed = embed
        self.author = author

        self.add_item(ChannelSelector())

class ChannelSelector(discord.ui.ChannelSelect):
    def __init__(self):
        super().__init__(
            placeholder="Select a channel...",
            min_values=1,
            max_values=1,
            channel_types=[discord.ChannelType.text]
        )

    async def callback(self, interaction: discord.Interaction):
        view: SendSelectView = self.view

        if interaction.user != view.author:
            return await interaction.response.send_message(
                "❌ Not your builder.",
                ephemeral=True
            )

        channel = self.values[0]

        try:
            await channel.send(embed=view.embed)

            await interaction.response.edit_message(
                content=f"✅ Sent to {channel.mention}",
                view=None
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "❌ Missing permission to send there.",
                ephemeral=True
            )
    # ================= BUTTONS =================


    @discord.ui.button(label="Title", style=discord.ButtonStyle.primary)
    async def edit_title(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(SimpleInputModal(self, "title"))

    @discord.ui.button(label="Description", style=discord.ButtonStyle.primary)
    async def edit_desc(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(SimpleInputModal(self, "description"))

    @discord.ui.button(label="Color", style=discord.ButtonStyle.secondary)
    async def edit_color(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(SimpleInputModal(self, "color"))

    @discord.ui.button(label="Footer", style=discord.ButtonStyle.secondary)
    async def edit_footer(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(SimpleInputModal(self, "footer"))

    @discord.ui.button(label="Image", style=discord.ButtonStyle.secondary)
    async def edit_image(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(SimpleInputModal(self, "image"))

    @discord.ui.button(label="Thumbnail", style=discord.ButtonStyle.secondary)
    async def edit_thumb(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(SimpleInputModal(self, "thumbnail"))

    @discord.ui.button(label="Add Field", style=discord.ButtonStyle.success)
    async def add_field(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(FieldModal(self))

    @discord.ui.button(label="Remove Title", style=discord.ButtonStyle.danger)
    async def remove_title(self, interaction: discord.Interaction, button: Button):
        self.embed.title = None
        await self.update(interaction)

    @discord.ui.button(label="Remove Desc", style=discord.ButtonStyle.danger)
    async def remove_desc(self, interaction: discord.Interaction, button: Button):
        self.embed.description = None
        await self.update(interaction)

    @discord.ui.button(label="Remove Footer", style=discord.ButtonStyle.danger)
    async def remove_footer(self, interaction: discord.Interaction, button: Button):
        self.embed.set_footer(text=None)
        await self.update(interaction)

    @discord.ui.button(label="Remove Field", style=discord.ButtonStyle.danger)
    async def remove_field(self, interaction: discord.Interaction, button: Button):
        if self.embed.fields:
            self.embed.remove_field(-1)
        await self.update(interaction)

    @discord.ui.button(label="Send", style=discord.ButtonStyle.success)
    async def send_embed(self, interaction: discord.Interaction, button: Button):

        if interaction.user != self.author:
            return await interaction.response.send_message(
            "❌ Not your builder.",
            ephemeral=True
        )

        view = SendSelectView(self.embed, self.author)

        await interaction.response.send_message(
            "📍 Select where to send the embed:",
            view=view,
            ephemeral=True
        )

        view = SendSelectView(self.embed, self.author)

        await interaction.response.send_message(
            "📍 Select where to send the embed:",
            view=view,
            ephemeral=True
        )

        view = SendSelectView(self.embed, self.author)

        item.disabled = True
        await interaction.response.edit_message(content="❌ Builder closed", view=self)

class SimpleInputModal(discord.ui.Modal):
    def __init__(self, builder, field_type):
        super().__init__(title=f"Edit {field_type}")
        self.builder = builder
        self.field_type = field_type

        self.input = discord.ui.TextInput(
            label=f"Enter {field_type}",
            required=False
        )
        self.add_item(self.input)

    async def on_submit(self, interaction: discord.Interaction):
        value = self.input.value

        if self.field_type == "title":
            self.builder.embed.title = value

        elif self.field_type == "description":
            self.builder.embed.description = value

        elif self.field_type == "color":
            colors = {
                "red": discord.Color.red(),
                "blue": discord.Color.blue(),
                "green": discord.Color.green(),
                "yellow": discord.Color.yellow(),
                "purple": discord.Color.purple(),
                "pink": discord.Color.from_rgb(255, 105, 180),
                "orange": discord.Color.orange(),
                "black": discord.Color.from_rgb(0, 0, 0),
                "white": discord.Color.from_rgb(255, 255, 255),
                "grey": discord.Color.greyple(),
                "gray": discord.Color.greyple(),
                "teal": discord.Color.teal(),
                "gold": discord.Color.gold(),
            }

            color_input = value.lower()

            if color_input in colors:
                self.builder.embed.color = colors[color_input]
            else:
                try:
                    self.builder.embed.color = discord.Color(int(color_input.strip("#"), 16))
                except:
                    pass

        elif self.field_type == "footer":
            self.builder.embed.set_footer(text=value)

        elif self.field_type == "image":
            self.builder.embed.set_image(url=value)

        elif self.field_type == "thumbnail":
            self.builder.embed.set_thumbnail(url=value)

        # ✅ THIS MUST BE INSIDE FUNCTION
        await self.builder.update(interaction)

# --- READY EVENT ---
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")

    try:
        # ❌ DO NOT CLEAR COMMANDS ANYMORE

        # ✅ FORCE SYNC TO YOUR GUILD
        synced = await bot.tree.sync(guild=GUILD_ID)

        print(f"✅ Synced {len(synced)} commands to guild")

    except Exception as e:
        print("❌ Sync error:", e)

    guild = bot.get_guild(GUILD_ID.id)

    if guild is None:
        print("❌ Guild not found. Skipping view registration.")
    else:
        for key in ROLE_CONFIG:
            bot.add_view(RoleView(ROLE_CONFIG[key], guild))
        print("✅ Bot ready")


@bot.tree.command(name="embed_builder", description="Open embed builder", guild=GUILD_ID)
@app_commands.checks.has_permissions(manage_messages=True)
async def embed_builder(interaction: discord.Interaction):
    view = EmbedBuilder(interaction.user)
    await interaction.response.send_message(
        embed=view.embed,
        view=view,
        ephemeral=True
    )

# --- FACTS COMMAND ---
@bot.tree.command(name="facts", description="Random Genshin fact", guild=GUILD_ID)
async def facts(interaction: discord.Interaction):
    facts_list = [
        "Mondstadt means Moon City",
        "Zhongli is 6000+ years old",
        "Nahida is youngest Archon",
        "Teyvat has seven nations",
        "Raiden Shogun rules Inazuma",
        "Furina is Hydro Archon",
        "Childe is Fatui Harbinger",
        "Scaramouche became Wanderer",
        "Celestia floats in the sky",
        "Genshin uses gacha system"
    ]

    await interaction.response.send_message(
        f"✨ **Genshin Fact:**\n{random.choice(facts_list)}"
    )

# --- ASK COMMAND (TYPING EFFECT) ---
@bot.tree.command(name="ask", description="Ask AI",guild=GUILD_ID)
async def ask(interaction: discord.Interaction, question: str):
    await interaction.response.defer()

    answer = offline_ai(question)
    msg = await interaction.followup.send("🤖 Thinking...")

    await asyncio.sleep(1)

    display = ""
    for i, ch in enumerate(answer):
        display += ch
        if i % 3 == 0:
            await msg.edit(content="🤖 " + display + "▌")
            await asyncio.sleep(0.02)

    await msg.edit(content="🤖 " + answer)

# --- HELP COMMAND ---
@bot.tree.command(name="bothelp", description="Help menu", guild=GUILD_ID)
async def bothelp(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🤖 Bot Help",
        description="Click buttons below",
        color=discord.Color.blue()
    )
    await interaction.response.send_message(embed=embed, view=HelpView(bot))

# --- CONTEXT MENU PIN (FIXED) ---
@app_commands.context_menu(name="📌 Pin Message")
@app_commands.guilds(GUILD_ID)  # ✅ THIS FIXES IT
@app_commands.checks.has_permissions(manage_messages=True)
async def pin_context(interaction: discord.Interaction, message: discord.Message):
    try:
        if message.pinned:
            await interaction.response.send_message(
                "⚠️ Already pinned.",
                ephemeral=True
            )
            return

        await message.pin(reason=f"Pinned by {interaction.user}")

        await interaction.response.send_message(
            f"📌 Message pinned by {interaction.user.mention}"
        )

    except discord.Forbidden:
        await interaction.response.send_message(
            "❌ Missing permission: Manage Messages",
            ephemeral=True
        )

    except discord.HTTPException as e:
        await interaction.response.send_message(
            f"❌ Discord error:\n`{e}`",
            ephemeral=True
        )

    except Exception as e:
        await interaction.response.send_message(
            f"❌ Error:\n`{e}`",
            ephemeral=True
        )

# =========================
# 🔹 SETUP ROLES (WITH WELCOME PANEL)
# =========================

@bot.tree.command(name="setup_roles", description="Create role panels", guild=GUILD_ID)
@app_commands.checks.has_permissions(manage_roles=True)
async def setup_roles(interaction: discord.Interaction):

    await interaction.response.send_message("⚙️ Creating panels...", ephemeral=True)

    # ✅ PERMISSION CHECK (FIXES YOUR ERROR)
    perms = interaction.channel.permissions_for(interaction.guild.me)
    if not perms.send_messages:
        return await interaction.followup.send(
            "❌ I don't have permission to send messages here.",
            ephemeral=True
        )

    data = load_data()

    # delete old bot messages
    async for msg in interaction.channel.history(limit=50):
        if msg.author == bot.user:
            try:
                await msg.delete()
            except:
                pass

    panels = {}

    # ✅ FIXED FUNCTION
    def build_description(roles):
        text = ""
        divider = "✧ ───────────── ✧"

        for i, (name, emoji, role_id) in enumerate(roles):
            text += f"{emoji} **@{name}**\n"

            if i != len(roles) - 1:
                text += f"{divider}\n\n"

        return text

    async def send_panel(key, title, color):
        embed = discord.Embed(
            title=title,
            description=build_description(ROLE_CONFIG[key]),
            color=color
        )

        try:
            msg = await interaction.channel.send(
                embed=embed,
                view=RoleView(ROLE_CONFIG[key], interaction.guild)
            )
        except discord.Forbidden:
            return await interaction.followup.send(
                "❌ Missing permissions to send messages.",
                ephemeral=True
            )

        panels[key] = {
            "message_id": msg.id,
            "title": title,
            "description": embed.description,
            "image": None
        }

        return msg

    # =========================
    # PANELS
    # =========================
    top_msg = await send_panel("colors", "🎨 COLOR ROLES", discord.Color.red())

    jump_url = f"https://discord.com/channels/{interaction.guild.id}/{interaction.channel.id}/{top_msg.id}"

    await send_panel("continent", "🌍 CONTINENT", discord.Color.green())
    await send_panel("age", "👤 AGE", discord.Color.blue())
    await send_panel("pronouns", "🗣 PRONOUNS", discord.Color.purple())
    await send_panel("games", "🎮 GAMES", discord.Color.orange())
    await send_panel("gender", "🏳️ GENDER", discord.Color.magenta())
    await send_panel("ping", "📢 PINGS", discord.Color.gold())

    # =========================
    # ✅ CLEAN WELCOME PANEL (FIXED)
    # =========================
    welcome = discord.Embed(
        title="Welcome to the reaction roles channel!",
        description=(
            "Choose your roles below.\n\n"
            f"[JUMP TO TOP]({jump_url})"
        ),
        color=discord.Color.teal()
    )

    welcome.set_image(
        url="https://cdn.discordapp.com/attachments/1370805231624912896/1497743413108539393/66ebf6ebc6f23c53133d98a8d56e2ed2-removebg-preview.png"
    )

    welcome_msg = await interaction.channel.send(embed=welcome)

    panels["welcome"] = {
        "message_id": welcome_msg.id,
        "title": welcome.title,
        "description": welcome.description,
        "image": welcome.image.url
    }

    # ✅ SAVE JSON
    data[str(interaction.guild.id)] = panels
    save_data(data)

# ========================= edit_panel COMMAND =========================

@bot.tree.command(name="edit_panel", description="Edit a role panel", guild=GUILD_ID)
@app_commands.checks.has_permissions(manage_roles=True)
@app_commands.describe(
    panel="Panel name (colors, continent, age, pronouns, games, gender, ping, welcome)",
    new_title="New title",
    new_description="New description",
    image_url="New image/banner URL"
)
async def edit_panel(
    interaction: discord.Interaction,
    panel: str,
    new_title: str = None,
    new_description: str = None,
    image_url: str = None
):
    data = load_data()
    guild_data = data.get(str(interaction.guild.id), {})

    if panel not in guild_data:
        return await interaction.response.send_message(
            "❌ Panel not found. Use /setup_roles first.",
            ephemeral=True
        )

    panel_data = guild_data[panel]
    msg_id = panel_data["message_id"]

    try:
        msg = await interaction.channel.fetch_message(msg_id)
    except:
        return await interaction.response.send_message(
            "❌ Could not find the panel message.",
            ephemeral=True
        )

    embed = msg.embeds[0]

    # ✅ EDIT TITLE
    if new_title:
        embed.title = new_title
        panel_data["title"] = new_title

    # ✅ EDIT DESCRIPTION (for welcome panel mainly)
    if new_description:
        embed.description = new_description
        panel_data["description"] = new_description

    # ✅ EDIT IMAGE
    if image_url:
        embed.set_image(url=image_url)
        panel_data["image"] = image_url

    await msg.edit(embed=embed)

    save_data(data)

    await interaction.response.send_message(
        f"✅ `{panel}` panel updated!",
        ephemeral=True
    )

    
# =========================
# 🔹 RUN
# =========================

# REGISTER CONTEXT MENU
bot.tree.add_command(pin_context)

bot.run(DISCORD_TOKEN)