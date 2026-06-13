import discord
from discord.ext import commands
from discord import app_commands
import asyncio

# =========================
# 봇 토큰 및 설정
# =========================

import os

TOKEN = os.getenv("TOKEN")

OWNER_IDS = {
    1411305945933283371,
    881530352353542164,
    987654321098765432
}

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
intents.members = True 

bot = commands.Bot(command_prefix="!", intents=intents)

# =========================
# 인증 버튼
# =========================
class VerificationView(discord.ui.View):
    def __init__(self, role):
        super().__init__(timeout=None)
        self.role = role

    @discord.ui.button(
        label="인증하기",
        style=discord.ButtonStyle.green,
        emoji="✅"
    )
    async def verify_button(self, interaction, button):

        if self.role in interaction.user.roles:
            await interaction.response.send_message(
                "❌ 이미 인증된 상태입니다.",
                ephemeral=True
            )
            return

        try:
            await interaction.user.add_roles(self.role)

            await interaction.response.send_message(
                f"✅ 인증 완료!\n{self.role.mention} 역할이 지급되었습니다.",
                ephemeral=True
            )

        except Exception as e:
            await interaction.response.send_message(
                f"❌ 오류: {e}",
                ephemeral=True
            )
# =========================
# 봇 실행 및 명령어 동기화
# =========================
@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"슬래시 명령어 동기화 완료: {len(synced)}개")
    except Exception as e:
        print(e)
    print(f"로그인됨: {bot.user}")

# =========================
# 공통 권한 체크 함수
# =========================
def check_owner_and_admin(author):
    if author.id not in OWNER_IDS:
        return False, "니새끼는 권한없다 ㅇㅇ.."

    return True, ""
# =========================
# 🔄 [수정] 인증메세지 기능 (!인증메세지 @역할 & /인증메세지 @역할)
# =========================
async def process_verify_setup(interaction_or_ctx, 역할: discord.Role):
    is_interaction = isinstance(interaction_or_ctx, discord.Interaction)
    author = interaction_or_ctx.user if is_interaction else interaction_or_ctx.author
    
    allowed, msg = check_owner_and_admin(author)
    if not allowed:
        if is_interaction: await interaction_or_ctx.response.send_message(msg, ephemeral=True)
        else: await interaction_or_ctx.send(msg)
        return

    # 임베드 창 구성
    embed = discord.Embed(
        title="🔒 서버 멤버 인증",
        description="아래 **인증하기** 버튼을 누르면 서버 인증이 완료되며 자동으로 역할이 지급됩니다.",
        color=discord.Color.green()
    )
    embed.add_field(name="지급되는 역할", value=역할.mention, inline=False)
    
    # 버튼을 담은 뷰 생성
    view = VerificationView(역할)

    # 메시지 전송
    if is_interaction: 
        await interaction_or_ctx.response.send_message("인증 패널을 생성했습니다.", ephemeral=True)
        await interaction_or_ctx.channel.send(embed=embed, view=view)
    else: 
        await interaction_or_ctx.send(embed=embed, view=view)

@bot.command(name="인증메세지")
async def verify_ctx(ctx, 역할: discord.Role): 
    await process_verify_setup(ctx, 역할)

@bot.tree.command(name="인증메세지", description="버튼을 누르면 지정한 역할을 지급하는 인증 패널을 만듭니다.")
@app_commands.describe(역할="버튼을 눌렀을 때 지급할 역할을 선택하세요.")
async def verify_slash(interaction: discord.Interaction, 역할: discord.Role): 
    await process_verify_setup(interaction, 역할)

# =========================
# 1. 서버 정보 (!서버정보 & /서버정보)
# =========================
async def process_server_info(interaction_or_ctx):
    is_interaction = isinstance(interaction_or_ctx, discord.Interaction)
    author = interaction_or_ctx.user if is_interaction else interaction_or_ctx.author
    guild = interaction_or_ctx.guild

    allowed, msg = check_owner_and_admin(author)
    if not allowed:
        if is_interaction: await interaction_or_ctx.response.send_message(msg, ephemeral=True)
        else: await interaction_or_ctx.send(msg)
        return

    total_members = guild.member_count
    bot_count = sum(1 for member in guild.members if member.bot)
    user_count = total_members - bot_count
    text_channels = len(guild.text_channels)
    voice_channels = len(guild.voice_channels)
    categories = len(guild.categories)
    created_at = guild.created_at.strftime("%Y-%m-%d")

    embed = discord.Embed(title=f"📊 {guild.name} 서버 정보", color=discord.Color.blue())
    if guild.icon: embed.set_thumbnail(url=guild.icon.url)
    embed.add_field(name="👑 서버 주인", value=f"{guild.owner.mention if guild.owner else '없음'}", inline=True)
    embed.add_field(name="🆔 서버 ID", value=f"`{guild.id}`", inline=True)
    embed.add_field(name="📅 서버 개설일", value=f"`{created_at}`", inline=True)
    embed.add_field(name="👥 멤버 현황", value=f"전체: `{total_members}명` \n유저: `{user_count}명` | 봇: `{bot_count}개`", inline=False)
    embed.add_field(name="📁 채널 현황", value=f"카테고리: `{categories}개` \n채팅: `{text_channels}개` | 음성: `{voice_channels}개`", inline=False)
    embed.set_footer(text=f"요청자: {author.name}", icon_url=author.display_avatar.url)

    if is_interaction: await interaction_or_ctx.response.send_message(embed=embed)
    else: await interaction_or_ctx.send(embed=embed)

@bot.command(name="서버정보")
async def server_info_ctx(ctx): await process_server_info(ctx)

@bot.tree.command(name="서버정보", description="서버의 상세 정보를 확인합니다.")
async def server_info_slash(interaction: discord.Interaction): await process_server_info(interaction)

# =========================
# 2. 디엠 전송 (!디엠 & /디엠)
# =========================
async def process_send_dm(interaction_or_ctx, 대상: str, 내용: str):
    is_interaction = isinstance(interaction_or_ctx, discord.Interaction)
    author = interaction_or_ctx.user if is_interaction else interaction_or_ctx.author
    guild = interaction_or_ctx.guild

    allowed, msg = check_owner_and_admin(author)
    if not allowed:
        if is_interaction: await interaction_or_ctx.response.send_message(msg, ephemeral=True)
        else: await interaction_or_ctx.send(msg)
        return

    if is_interaction: await interaction_or_ctx.response.send_message("DM 전송 프로세스 시작 중...")
    else: await interaction_or_ctx.send("DM 전송 프로세스 시작 중...")

    send_msg_func = interaction_or_ctx.followup.send if is_interaction else interaction_or_ctx.send

    if 대상 in ["everyone", "@everyone"]:
        success_count = 0
        fail_count = 0
        for member in guild.members:
            if member.bot: continue
            try:
                await member.send(내용)
                success_count += 1
                await asyncio.sleep(0.2)
            except Exception:
                fail_count += 1
        await send_msg_func(f"📢 전체 DM 전송 완료! (성공: {success_count}명, 실패: {fail_count}명)")
    else:
        try:
            user_id = int("".join(filter(str.isdigit, 대상)))
            member = guild.get_member(user_id) or await guild.fetch_member(user_id)
            await member.send(내용)
            await send_msg_func(f"✅ {member.mention} 님에게 DM을 보냈습니다.")
        except Exception as e:
            await send_msg_func(f"❌ DM 전송 실패 (오류: {e})")

@bot.command(name="디엠")
async def send_dm_ctx(ctx, 대상: str, *, 내용: str): await process_send_dm(ctx, 대상, 내용)

@bot.tree.command(name="디엠", description="특정 유저나 everyone에게 DM을 보냅니다.")
@app_commands.describe(대상="@멘션 또는 everyone 입력", 내용="보낼 메시지 내용")
async def send_dm_slash(interaction: discord.Interaction, 대상: str, 내용: str): await process_send_dm(interaction, 대상, 내용)

# =========================
# 3. 채널 생성 (!채널생성 & /채널생성)
# =========================
async def process_create_channels(interaction_or_ctx, 이름: str, 갯수: int):
    is_interaction = isinstance(interaction_or_ctx, discord.Interaction)
    author = interaction_or_ctx.user if is_interaction else interaction_or_ctx.author
    guild = interaction_or_ctx.guild

    allowed, msg = check_owner_and_admin(author)
    if not allowed:
        if is_interaction: await interaction_or_ctx.response.send_message(msg, ephemeral=True)
        else: await interaction_or_ctx.send(msg)
        return

    if 갯수 > 100:
        if is_interaction: await interaction_or_ctx.response.send_message("최대 100개까지만 가능합니다.", ephemeral=True)
        else: await interaction_or_ctx.send("최대 100개까지만 가능합니다.")
        return

    if is_interaction: await interaction_or_ctx.response.send_message(f"채널 {갯수}개 생성 중...")
    else: await interaction_or_ctx.send(f"채널 {갯수}개 생성 중...")

    for i in range(1, 갯수 + 1):
        await guild.create_text_channel(f"{이름}-{i}")

@bot.command(name="채널생성")
async def create_channels_ctx(ctx, 이름: str, 갯수: int): await process_create_channels(ctx, 이름, 갯수)

@bot.tree.command(name="채널생성", description="채널을 여러 개 연속으로 생성합니다.")
async def create_channels_slash(interaction: discord.Interaction, 이름: str, 갯수: int): await process_create_channels(interaction, 이름, 갯수)

# =========================
# 4. 채널 삭제 (!채널삭제 & /채널삭제)
# =========================
async def process_delete_channels(interaction_or_ctx, 갯수: int):
    is_interaction = isinstance(interaction_or_ctx, discord.Interaction)
    author = interaction_or_ctx.user if is_interaction else interaction_or_ctx.author
    guild = interaction_or_ctx.guild

    allowed, msg = check_owner_and_admin(author)
    if not allowed:
        if is_interaction: await interaction_or_ctx.response.send_message(msg, ephemeral=True)
        else: await interaction_or_ctx.send(msg)
        return

    if 갯수 > 100:
        if is_interaction: await interaction_or_ctx.response.send_message("최대 100개까지만 가능합니다.", ephemeral=True)
        else: await interaction_or_ctx.send("최대 100개까지만 가능합니다.")
        return

    channels = guild.text_channels[-갯수:]
    if is_interaction: await interaction_or_ctx.response.send_message(f"채널 {len(channels)}개 삭제 중...")
    else: await interaction_or_ctx.send(f"채널 {len(channels)}개 삭제 중...")

    for channel in channels:
        try: await channel.delete()
        except Exception: pass

@bot.command(name="채널삭제")
async def delete_channels_ctx(ctx, 갯수: int): await process_delete_channels(ctx, 갯수)

@bot.tree.command(name="채널삭제", description="최근에 생성된 채널들을 삭제합니다.")
async def delete_channels_slash(interaction: discord.Interaction, 갯수: int): await process_delete_channels(interaction, 갯수)

# =========================
# 5. 도배 (!도배 & /도배)
# =========================
async def process_spam(interaction_or_ctx, 채널갯수: int, 메세지갯수: int, 내용: str):
    is_interaction = isinstance(interaction_or_ctx, discord.Interaction)
    author = interaction_or_ctx.user if is_interaction else interaction_or_ctx.author
    guild = interaction_or_ctx.guild

    allowed, msg = check_owner_and_admin(author)
    if not allowed:
        if is_interaction: await interaction_or_ctx.response.send_message(msg, ephemeral=True)
        else: await interaction_or_ctx.send(msg)
        return

    if 채널갯수 > 100 or 메세지갯수 > 20:
        err = "제한 범위를 초과했습니다. (채널 최대 100개, 메시지 최대 20번)"
        if is_interaction: await interaction_or_ctx.response.send_message(err, ephemeral=True)
        else: await interaction_or_ctx.send(err)
        return

    if is_interaction: await interaction_or_ctx.response.send_message("메시지 도배 전송 중...")
    else: await interaction_or_ctx.send("메시지 도배 전송 중...")

    channels = guild.text_channels[:채널갯수]
    for channel in channels:
        try:
            for _ in range(메세지갯수):
                await channel.send(내용)
        except Exception: pass

@bot.command(name="도배")
async def spam_ctx(ctx, 채널갯수: int, 메세지갯수: int, *, 내용: str): await process_spam(ctx, 채널갯수, 메세지갯수, 내용)

@bot.tree.command(name="도배", description="여러 채널에 연속으로 메시지를 도배합니다.")
async def spam_slash(interaction: discord.Interaction, 채널갯수: int, 메세지갯수: int, 내용: str): await process_spam(interaction, 채널갯수, 메세지갯수, 내용)

# =========================
# 6. 역할 목록 (!역할목록 & /역할목록)
# =========================
async def process_role_list(interaction_or_ctx):
    is_interaction = isinstance(interaction_or_ctx, discord.Interaction)
    author = interaction_or_ctx.user if is_interaction else interaction_or_ctx.author
    guild = interaction_or_ctx.guild

    allowed, msg = check_owner_and_admin(author)
    if not allowed:
        if is_interaction: await interaction_or_ctx.response.send_message(msg, ephemeral=True)
        else: await interaction_or_ctx.send(msg)
        return

    roles = guild.roles
    role_text = "".join([f"- {role.name}\n" for role in roles if role.name != "@everyone"])
    if not role_text: role_text = "역할이 없습니다."

    res = f"현재 역할 목록:\n```{role_text}```"
    if is_interaction: await interaction_or_ctx.response.send_message(res)
    else: await interaction_or_ctx.send(res)

@bot.command(name="역할목록")
async def role_list_ctx(ctx): await process_role_list(ctx)

@bot.tree.command(name="역할목록", description="서버의 모든 역할 목록을 보여줍니다.")
async def role_list_slash(interaction: discord.Interaction): await process_role_list(interaction)

# =========================
# 7. 역할 지급 (!역할지급 & /역할지급)
# =========================
async def process_give_role(interaction_or_ctx, 유저: discord.Member, 역할: discord.Role):
    is_interaction = isinstance(interaction_or_ctx, discord.Interaction)
    author = interaction_or_ctx.user if is_interaction else interaction_or_ctx.author

    allowed, msg = check_owner_and_admin(author)
    if not allowed:
        if is_interaction: await interaction_or_ctx.response.send_message(msg, ephemeral=True)
        else: await interaction_or_ctx.send(msg)
        return

    try:
        await 유저.add_roles(역할)
        res = f"✅ {유저.mention} 에게 {역할.mention} 역할 지급 완료"
    except Exception as e:
        res = f"❌ 오류 발생: {e}"

    if is_interaction: await interaction_or_ctx.response.send_message(res)
    else: await interaction_or_ctx.send(res)

@bot.command(name="역할지급")
async def give_role_ctx(ctx, 유저: discord.Member, 역할: discord.Role): await process_give_role(ctx, 유저, 역할)

@bot.tree.command(name="역할지급", description="지정한 유저에게 역할을 지급합니다.")
async def give_role_slash(interaction: discord.Interaction, 유저: discord.Member, 역할: discord.Role): await process_give_role(interaction, 유저, 역할)
@bot.command()
async def 내아이디(ctx):
    await ctx.send(ctx.author.id)

# 봇 시작
bot.run(TOKEN)