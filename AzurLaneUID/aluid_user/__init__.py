import re

from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV
from gsuid_core.utils.database.api import get_uid
from gsuid_core.utils.database.models import GsBind

from ..utils.error_reply import get_error_reply

sv_user_bind = SV("碧蓝用户绑定")


@sv_user_bind.on_prefix(("绑定",))
async def bind_azur_lane_uid(bot: Bot, ev: Event):
    """绑定碧蓝航线UID"""
    logger.info("开始执行[绑定UID]")

    # 获取UID
    uid = ev.text.strip()
    if not uid:
        await bot.send(get_error_reply("MISSING_PARAMETER"))
        return

    # 验证UID格式（假设UID为9位数字）
    if not re.match(r"^\d{9}$", uid):
        await bot.send(get_error_reply("INVALID_UID"))
        return

    try:
        # 绑定UID
        result = await GsBind.insert_uid(
            user_id=ev.user_id,
            bot_id=ev.bot_id,
            uid=uid,
            group_id=ev.group_id,
            game_name="al",
        )

        if result == 0:
            await bot.send(f"✅ 绑定成功！\nUID: {uid}")
        elif result == -2:
            await bot.send("❌ 该UID已经被绑定过了")
        elif result == -1:
            await bot.send("❌ UID格式不正确")
        elif result == -3:
            await bot.send("❌ UID必须为数字")
        else:
            await bot.send(get_error_reply("BIND_FAILED"))

    except Exception as e:
        logger.error(f"绑定UID失败: {e}")
        await bot.send(get_error_reply("BIND_FAILED"))


@sv_user_bind.on_fullmatch(("解绑",))
async def unbind_azur_lane_uid(bot: Bot, ev: Event):
    """解绑碧蓝航线UID"""
    logger.info("开始执行[解绑UID]")

    try:
        # 获取当前绑定的UID
        current_uid = await GsBind.get_uid_by_game(ev.user_id, ev.bot_id, "al")
        if not current_uid:
            await bot.send(get_error_reply("USER_NOT_BOUND"))
            return

        # 删除绑定
        result = await GsBind.delete_uid(
            user_id=ev.user_id, bot_id=ev.bot_id, uid=current_uid, game_name="al"
        )

        if result == 0:
            await bot.send(f"✅ 解绑成功！\n已解绑UID: {current_uid}")
        else:
            await bot.send("❌ 解绑失败，请稍后重试")

    except Exception as e:
        logger.error(f"解绑UID失败: {e}")
        await bot.send("❌ 解绑失败，请稍后重试")


@sv_user_bind.on_fullmatch(("我的信息", "绑定信息"))
async def get_user_info(bot: Bot, ev: Event):
    """查看用户绑定信息"""
    logger.info("开始执行[查看绑定信息]")

    try:
        # 获取当前绑定的UID
        current_uid = await GsBind.get_uid_by_game(ev.user_id, ev.bot_id, "al")

        if not current_uid:
            await bot.send(get_error_reply("USER_NOT_BOUND"))
            return

        # 构建信息消息
        info_msg = f"""
👤 用户绑定信息

🆔 绑定UID: {current_uid}
🎮 游戏: 碧蓝航线
📅 绑定时间: 已绑定

💡 提示：
• 使用 'al解绑' 可以解除绑定
• 使用 'al绑定 [新UID]' 可以更换绑定
"""

        await bot.send(info_msg.strip())

    except Exception as e:
        logger.error(f"获取用户信息失败: {e}")
        await bot.send("❌ 获取用户信息失败，请稍后重试")
