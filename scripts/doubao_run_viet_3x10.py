#!/usr/bin/env python3
"""Resumable Doubao Seedance 2.0 Fast 3x10s runner for Vietnamese no-preapproval series:
  - VS1 (viet-street-01-heal-low): 6 Saigon street interviewees (2 per 10s clip)
  - VM1 (viet-cinema-01-nho-em): 6 Vietnamese cinema moments saying 'Nhớ' (2 per 10s clip)

Automatically tries Doubao VN (#2: C1EAEA8E5002577BB080C09395D633D9) then Doubao TH (#1: 0AA697B937343B31A0D936B7539ECC90),
ensures 9:16 · 10s, deduplicates by MD5, and exits cleanly if both accounts' daily free quotas are exhausted.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doubao_run_ep17 as db

REPO = Path(__file__).resolve().parent.parent

ACCOUNTS = [
    ("0AA697B937343B31A0D936B7539ECC90", "豆包 #1 (TH)"),
    ("C1EAEA8E5002577BB080C09395D633D9", "豆包 #2 (VN)"),
]

EPISODES = {
    "vs1": {
        "pid": "viet-street-01-heal-low",
        "clips": [
            (
                "part1",
                "竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然日光实拍质感，地道越南本土面孔（自然暖肤色，无韩系冷白磨皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n"
                "【第 0 到 5 秒 · 镜头一】：胡志明市绿植法式黄墙骑楼下的露天越南滴漏咖啡小木桌旁，一位24岁温柔亲切的越南女生（乌黑披肩长发，穿浅杏色棉麻短袖衬衫），画外一只手持街头采访麦克风递到她嘴边，她眼眶微润却带着释然温暖的微笑对着镜头用清晰自然的南方越南语说：“Cứ khóc một trận thật đã, rồi sáng mai dậy uống ly cà phê sữa đá, từ từ thôi.”\n"
                "【第 5 到 10 秒 · 镜头二（干脆切镜）】：胡志明市阳光斑驳的街头人行道摩托旁，一位27岁爽朗真诚的越南年轻上班族男生（干净短黑发，穿浅蓝色短袖衬衫，手里拎着头盔），对着递过来的街采麦克风认真微笑点头，用清晰地道的越南语说：“Đừng nghĩ xa quá, chỉ cần cố gắng sống tốt ngày hôm nay là đủ giỏi rồi.”\n"
                "硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。",
            ),
            (
                "part2",
                "竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n"
                "【第 0 到 5 秒 · 镜头一】：西贡绿树成荫的书店街旁，一位22岁清秀元气的越南女大学生（清爽低马尾，穿白色圆领T恤背帆布包），对着画外递来的街采麦克风温柔微笑，用清晰自然的越南语说：“Mình tắt điện thoại đi ngủ sớm, cho bản thân được phép mệt mỏi một chút.”\n"
                "【第 5 到 10 秒 · 镜头二（干脆切镜）】：傍晚微风吹拂的西贡河畔栏杆旁，一位29岁温和踏实的越南男白领（穿深藏青休闲Polo衫），长舒一口气露出安心笑容，对着街采麦克风用清晰地道的越南语说：“Về nhà ăn một bữa cơm mẹ nấu, tự nhiên thấy mọi chuyện chẳng còn đáng sợ nữa.”\n"
                "硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。",
            ),
            (
                "part3",
                "竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，温暖治愈人间烟火实拍质感，地道越南本土面孔，全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n"
                "【第 0 到 5 秒 · 镜头一】：西贡傍晚暖黄灯泡亮起的街头越南米粉小摊前，一位52岁慈祥朴实的越南阿姨店主（系着干净围裙，眼角带着温暖笑纹），对着递来的街采麦克风慈爱温柔地笑着，用清晰饱含关怀的越南语说：“Khó khăn nào rồi cũng qua thôi con ơi, trời không tuyệt đường ai bao giờ đâu.”\n"
                "【第 5 到 10 秒 · 镜头二（干脆切镜）】：金色夕阳洒满的西贡桥头，一位32岁成熟的越南男摄影师（挂着复古相机，穿军绿休闲衬衫，健康小麦肤色），迎着夕阳逆光对街采麦克风温暖释然微笑，用清晰地道的越南语说：“Cảm ơn lúc tồi tệ nhất đó, vì nhờ vậy mình mới biết thương bản thân hơn.”\n"
                "硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。",
            ),
        ],
    },
    "vm1": {
        "pid": "viet-cinema-01-nho-em",
        "clips": [
            (
                "part1",
                "竖屏 9:16 越南院线文艺爱情电影质感实拍片段，总时长 10 秒，35mm 电影浅景深镜头，包含两个各 5 秒的独立电影镜头，地道越南本土年轻演员面孔（自然真实肤质，无网红磨皮滤镜），全程清晰深情的越南语同期声台词直出、口型精准同步、无背景音乐、严禁任何字幕水印文字：\n"
                "【第 0 到 5 秒 · 镜头一（雨夜骑楼告白）】：夜晚细雨中的西贡老城区暖黄路灯下，25岁越南男主角撑着一把黑伞，雨水顺着伞沿滴落，他眼眶微红、目光深情克制地望着镜头方向轻声用越南语说：“Anh nhớ em nhiều lắm, em có biết không?”\n"
                "【第 5 到 10 秒 · 镜头二（干脆切镜 · 火车隔窗挥手）】：午后柔和阳光下的越南复古火车车厢靠窗座位，23岁清纯温婉的越南长发女主角靠在车窗边，眼含泪光却努力微笑着轻轻挥手，用温柔不舍的越南语说：“Đi tới đâu em cũng sẽ nhớ anh thôi.”\n"
                "硬性要求：第 5.0 秒干脆切镜，台词里的 nhớ 发音清晰饱满，两句均在各自 5 秒内自然说完，画面无任何字幕。",
            ),
            (
                "part2",
                "竖屏 9:16 越南院线温情电影质感实拍片段，总时长 10 秒，35mm 电影浅景深镜头，包含两个各 5 秒的独立电影镜头，地道越南本土演员面孔，全程清晰动人的越南语同期声台词直出、口型精准同步、无背景音乐、严禁任何字幕水印文字：\n"
                "【第 0 到 5 秒 · 镜头一（深夜阳台想家）】：城市深夜微风吹拂的公寓小阳台，远处万家灯火柔和虚化，26岁越南独居女生披着薄针织开衫靠在栏杆旁，低头看了一眼手机后抬头轻声叹气，眼圈泛红用越南语说：“Muộn thế này rồi, tự nhiên lại nhớ nhà quá.”\n"
                "【第 5 到 10 秒 · 镜头二（干脆切镜 · 外婆庭院牵手）】：越南乡下绿树芭蕉掩映的温暖老屋木门前，68岁满头银丝、慈祥质朴的越南外婆双手握着年轻人的手，眼里泛着温柔泪花慈爱地用越南语说：“Ở thành phố mệt quá thì về nhé, ngoại nhớ con lắm.”\n"
                "硬性要求：第 5.0 秒干脆切镜，台词里的 nhớ 发音清晰感人，两句均在各自 5 秒内自然说完，画面无任何字幕。",
            ),
            (
                "part3",
                "竖屏 9:16 越南院线治愈电影质感实拍片段，总时长 10 秒，35mm 电影浅景深镜头，包含两个各 5 秒的独立电影镜头，地道越南本土年轻演员面孔，全程清晰温柔的越南语同期声台词直出、口型精准同步、无背景音乐、严禁任何字幕水印文字：\n"
                "【第 0 到 5 秒 · 镜头一（木窗咖啡馆重逢）】：午后斜阳穿过百叶木窗洒进的西贡复古咖啡馆，28岁温和帅气的越南男生坐在木桌前偶遇故人，怔了一下后露出苦涩又温柔的微笑，用低沉清晰的越南语说：“Tưởng quên rồi, mà gặp lại mới biết vẫn còn nhớ.”\n"
                "【第 5 到 10 秒 · 镜头二（干脆切镜 · 海边夕阳释然）】：越南岘港金色日落海滩边，海风轻轻吹起24岁越南女生的乌黑长发，她在漫天暖橘色晚霞逆光中转头看向镜头，眼角闪着泪光却露出无比释然灿烂的微笑，用温柔越南语说：“Cảm ơn vì đã từng nhớ nhau đến vậy.”\n"
                "硬性要求：第 5.0 秒干脆切镜，台词里的 nhớ 发音清晰动听，两句均在各自 5 秒内自然说完，画面无任何字幕。",
            ),
        ],
    },
    "vs2": {
        "pid": "viet-street-02-money-lost",
        "clips": [
            ('part1', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：胡志明市第一郡玻璃写字楼门口的台阶旁，一位26岁干练又略显疲惫的越南女白领（黑色直发别在耳后，穿米白色衬衫，挂着工牌），对着画外递来的街采麦克风无奈地苦笑，用清晰自然的越南语说：“Mất đi những giấc ngủ ngon, tối nào nằm xuống đầu óc cũng toàn là công việc.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：西贡街边停着的摩托车旁，一位28岁晒得黝黑的越南外卖骑手小哥（戴着绿色头盔、穿绿色骑手外套），手扶车把轻轻叹了口气，对着街采麦克风用清晰地道的越南语说：“Ít được về quê ăn Tết trọn vẹn với ba mẹ, lúc nào cũng vội vội vàng vàng.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'),
            ('part2', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：西贡老街一间挂满衣服的小服装店门口，一位30岁爽朗的越南女店主（扎着低丸子头，穿碎花短袖上衣），一边整理衣架一边自嘲地笑着摇头，对着街采麦克风用清晰自然的越南语说：“Bạn bè rủ đi chơi toàn hẹn để lần sau, riết rồi chẳng ai rủ mình nữa.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：夜晚灯光下的西贡科技园区路边，一位27岁戴黑框眼镜的越南程序员男生（穿灰色连帽卫衣，背着电脑包），停顿一下认真地看着镜头，语气带着惋惜，用清晰地道的越南语说：“Mất đi sức khỏe lúc hai mươi mấy tuổi, giờ nhìn lại thấy tiếc thanh xuân lắm.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'),
            ('part3', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：清晨西贡街角摆满鲜花的小花摊前，一位45岁朴实温暖的越南花摊大姐（戴着斗笠，穿浅紫色碎花套装），手里抱着一束花，眼眶微红却露出欣慰的笑容，对着街采麦克风用清晰自然的越南语说：“Cực thì có cực thật, nhưng nhìn con cái được đi học đàng hoàng là thấy xứng đáng.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：西贡老骑楼下一个小小的修表摊，一位68岁慈祥的越南老师傅（花白短发，戴着老花镜，穿洗旧的浅蓝衬衫），放下手中的小螺丝刀，温柔地看着镜头慢慢说，用清晰地道的越南语说：“Tiền kiếm cả đời cũng chẳng hết, nhớ giữ sức khỏe để còn thương người bên cạnh.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'),
        ],
    },
    "vs3": {
        "pid": "viet-street-03-day-off",
        "clips": [('part1', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：西贡老公寓楼下的路边，一位25岁略显疲惫的越南女上班族（黑色长发扎低马尾，穿浅灰色针织开衫，背着帆布包），听到问题后眼睛一亮笑出声，对着画外递来的街采麦克风用清晰自然的越南语说：“Ngủ một giấc thật đã, không đặt báo thức luôn.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：西贡街边的小面馆门口，一位28岁憨厚的越南男生（短黑发，穿深蓝色 Polo 衫，手里拎着摩托头盔），挠挠头温暖地笑着，对着街采麦克风用清晰地道的越南语说：“Chở mẹ đi ăn một tô phở thật ngon.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'), ('part2', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：西贡第一郡人行道上停着的摩托车旁，一位24岁阳光爱玩的越南女生（齐肩短发，戴墨镜推在头顶，穿白色T恤和牛仔外套），兴奋地比划着，对着街采麦克风用清晰自然的越南语说：“Chạy xe ra Vũng Tàu ngắm biển một mình.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：西贡住宅区小巷口的杂货店前，一位35岁温和的越南爸爸（短发，穿浅灰色衬衫，袖子挽起），想了想露出温柔的笑容，对着街采麦克风用清晰地道的越南语说：“Ở nhà nấu cơm, xem phim với con.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'), ('part3', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：西贡绿荫街角的露天咖啡小木凳旁，一位27岁文艺的越南女生（乌黑长发，穿米色亚麻连衣裙，手边一杯冰咖啡），慢悠悠地靠在椅背上笑着，对着街采麦克风用清晰自然的越南语说：“Ngồi quán cà phê cả ngày, không nghĩ gì hết.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：西贡汽车站附近的路边，一位55岁朴实的越南大叔（花白短发，穿洗旧的卡其色工作衬衫，皮肤黝黑），停顿一下眼神有点湿润，对着街采麦克风慢慢地用清晰地道的越南语说：“Về quê thăm ba mẹ, lâu lắm rồi chưa về.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。')],
    },
    "vm2": {
        "pid": "viet-cinema-02-dung-di",
        "clips": [('part1', '竖屏 9:16 越南院线电影质感实拍片段，总时长 10 秒，35mm 电影浅景深镜头，包含两个各 5 秒的独立电影镜头，地道越南本土演员面孔（自然真实肤质，无网红磨皮滤镜），全程清晰动情的越南语同期声台词直出、口型精准同步、无背景音乐、严禁任何字幕水印文字：\n【第 0 到 5 秒 · 镜头一（机场安检口拉住衣袖）】：灯光明亮的越南新山一机场安检口前，24岁越南女主角（乌黑长发，穿白色针织衫）一把拉住男友的衣袖，泪水在眼眶里打转，哽咽着用越南语说：“Đừng đi mà, anh ở lại với em được không?”\n【第 5 到 10 秒 · 镜头二（干脆切镜 · 雨夜公交站）】：夜雨中的西贡街头公交站，昏黄路灯下，26岁越南男主角浑身被雨淋湿，望着正要上车的女孩背影，声音发颤地用越南语喊：“Em đừng đi, cho anh một cơ hội nữa thôi.”\n硬性要求：第 5.0 秒干脆切镜，台词里的 Đừng đi 发音清晰饱满，两句均在各自 5 秒内自然说完，画面无任何字幕。'), ('part2', '竖屏 9:16 越南院线电影质感实拍片段，总时长 10 秒，35mm 电影浅景深镜头，包含两个各 5 秒的独立电影镜头，地道越南本土演员面孔（自然真实肤质，无网红磨皮滤镜），全程清晰动情的越南语同期声台词直出、口型精准同步、无背景音乐、严禁任何字幕水印文字：\n【第 0 到 5 秒 · 镜头一（乡下院门口的孩子）】：越南乡下清晨的老屋木门口，一位7岁越南小女孩（扎两个小辫子，穿碎花小裙子）紧紧抱住拎着行李要去城里打工的妈妈的腿，哭着用越南语说：“Mẹ ơi, mẹ đừng đi!”\n【第 5 到 10 秒 · 镜头二（干脆切镜 · 火车站送别）】：越南老火车站站台上，一位68岁满头白发的越南老父亲（穿旧中山装式浅色上衣）握着儿子的手久久不放，眼含泪光用越南语说：“Con đừng đi xa quá, ba già rồi.”\n硬性要求：第 5.0 秒干脆切镜，台词里的 Đừng đi 发音清晰饱满，两句均在各自 5 秒内自然说完，画面无任何字幕。'), ('part3', '竖屏 9:16 越南院线电影质感实拍片段，总时长 10 秒，35mm 电影浅景深镜头，包含两个各 5 秒的独立电影镜头，地道越南本土演员面孔（自然真实肤质，无网红磨皮滤镜），全程清晰动情的越南语同期声台词直出、口型精准同步、无背景音乐、严禁任何字幕水印文字：\n【第 0 到 5 秒 · 镜头一（河边渡口挽留）】：湄公河黄昏的木渡口，暖橘色夕阳洒在河面上，27岁越南男主角站在码头上，望着要上船的女孩，眼神坚定又不舍地用越南语说：“Đừng đi, ở lại đây với anh.”\n【第 5 到 10 秒 · 镜头二（干脆切镜 · 清晨门口的释然微笑）】：西贡老公寓清晨的门口，25岁越南女主角替要出远门的爱人整理衣领，眼角带泪却露出温柔的微笑，用轻柔的越南语说：“Đừng đi lâu quá nhé, em chờ anh về.”\n硬性要求：第 5.0 秒干脆切镜，台词里的 Đừng đi 发音清晰饱满，两句均在各自 5 秒内自然说完，画面无任何字幕。')],
    },
    "vs4": {
        "pid": "viet-street-04-small-joy",
        "clips": [('part1', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的河内街头真实路人受访镜头，自然实拍质感，地道越南北方本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道北方口音越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：河内还剑湖边绿树下的长椅旁，一位22岁清秀的越南女大学生（乌黑长发，穿白色针织开衫，抱着几本书），听到问题后低头笑了一下，对着画外递来的街采麦克风温柔地用清晰自然的越南语说：“Hôm qua mẹ gọi điện chỉ để hỏi con ăn cơm chưa.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：河内老城区清晨的法棍面包小推车旁，一位26岁爽朗的越南男生（短黑发，穿深绿色夹克，手里拿着刚买的法棍），咧嘴笑着举起面包，对着街采麦克风用清晰地道的越南语说：“Sáng nay ông bán bánh mì cho thêm một quả trứng.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'), ('part2', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的河内街头真实路人受访镜头，自然实拍质感，地道越南北方本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道北方口音越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：河内写字楼门口的人行道上，一位28岁干练的越南女白领（黑色短发，穿浅蓝色衬衫，挂着工牌），眼睛弯弯地笑着，对着街采麦克风用清晰自然的越南语说：“Tuần này được sếp khen một câu, vui cả ngày luôn.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：河内街边公交站台旁，一位19岁腼腆的越南男学生（短发，穿白色校服衬衫，背着双肩包），有点不好意思地笑着，对着街采麦克风用清晰地道的越南语说：“Đi xe buýt có người nhường ghế cho bà mình.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'), ('part3', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的河内街头真实路人受访镜头，自然实拍质感，地道越南北方本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道北方口音越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：河内住宅区小巷口的花店前，一位34岁温柔的越南妈妈（长发盘起，穿米色针织衫），手里拿着一张孩子画的小卡片，眼眶微红笑着，对着街采麦克风用清晰自然的越南语说：“Con gái tự viết thiệp tặng mình, chữ xấu mà thương lắm.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：河内还剑湖边清晨的石凳旁，一位70岁慈祥的越南老爷爷（花白短发，穿深色夹克，手边一壶热茶），慢慢放下茶杯温和地看着镜头，用清晰地道的越南语说：“Sáng nào cũng có bạn già ra hồ ngồi uống trà với mình.”\n硬性要求：第 5.0 秒准时切镜，两位受访者语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。')],
    },
    "vs5": {
        "pid": "viet-street-05-say-to-past",
        "clips": [('part1', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：西贡滨城市场外的人行道上，一位25岁温柔的越南女生（乌黑长发，穿淡粉色衬衫），微笑着眼神坚定，对着画外递来的街采麦克风用清晰自然的越南语说：“Đừng sợ, mọi chuyện rồi sẽ ổn thôi.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：西贡街边停着的摩托车旁，一位27岁阳光的越南男生（短黑发，穿白色T恤，手拿头盔），笑着拍拍胸口，对着街采麦克风用清晰地道的越南语说：“Bớt lo đi, mình làm được mà.”\n硬性要求：第 5.0 秒准时切镜，两位受访者听到问题后直接开口、不要停顿思考，语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'), ('part2', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：西贡写字楼前的绿化带旁，一位29岁干练的越南女白领（齐肩短发，穿浅灰色西装外套），无奈又好笑地摇头，对着街采麦克风用清晰自然的越南语说：“Ngủ sớm hơn, uống nhiều nước vào.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：西贡大学门口的树荫下，一位22岁戴眼镜的越南男大学生（短发，穿深蓝色格子衬衫，背着双肩包），挠挠头笑着，对着街采麦克风用清晰地道的越南语说：“Học tiếng Anh sớm đi, đừng lười nữa.”\n硬性要求：第 5.0 秒准时切镜，两位受访者听到问题后直接开口、不要停顿思考，语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。'), ('part3', '竖屏 9:16 真实手机街头采访短视频，总时长 10 秒，包含两个各 5 秒的胡志明市（西贡）街头真实路人受访镜头，自然实拍质感，地道越南本土面孔（自然暖肤色，无美颜冷白皮滤镜），全程清晰地道越南语同期声原声直出、口型完全同步、无背景音乐、严禁出现任何画面文字、字幕、台标或贴纸：\n【第 0 到 5 秒 · 镜头一】：西贡西贡河边的步道上，一位31岁的越南女生（长发扎成低马尾，穿米白色针织衫），眼眶微红却温暖地微笑，对着街采麦克风用清晰自然的越南语说：“Cảm ơn vì đã không bỏ cuộc.”\n【第 5 到 10 秒 · 镜头二（干脆切镜）】：西贡老街区的小茶摊旁，一位62岁慈祥的越南阿姨（花白短发，穿浅紫色碎花上衣），温柔地看着镜头，对着街采麦克风慢慢用清晰地道的越南语说：“Thương ba mẹ nhiều hơn khi còn có thể.”\n硬性要求：第 5.0 秒准时切镜，两位受访者听到问题后直接开口、不要停顿思考，语速自然流畅并在各自 5 秒内完整说完，画面绝对干净无任何字幕文字。')],
    },
}


def start_video_10s_916(cdp: db.TabCDP):
    db.start_fresh_video_chat(cdp)
    # Explicitly verify / switch duration to 10s as well as 9:16
    bar_txt = " ".join(cdp.ev("""[...document.querySelectorAll("button")].filter(b=>b.offsetParent&&/Seedance|·\\s*\\d+s/.test(b.innerText||"")).map(b=>b.innerText.replace(/\\s+/g," ").trim())""") or [])
    if "10s" not in bar_txt or "9:16" not in bar_txt:
        cdp.ev("""(() => {
          const b = [...document.querySelectorAll("button")].find(b=>b.offsetParent&&/·\\s*\\d+s/.test(b.innerText||""));
          if (b) b.click();
        })()""")
        time.sleep(1.2)
        cdp.ev("""(() => {
          const opt916 = [...document.querySelectorAll("*")].filter(e=>e.offsetParent&&e.children.length===0&&e.textContent.trim()==="9:16").pop();
          if (opt916) opt916.click();
        })()""")
        time.sleep(0.6)
        cdp.ev("""(() => {
          const opt10 = [...document.querySelectorAll("*")].filter(e=>e.offsetParent&&e.children.length===0&&/^10\\s*s$/i.test(e.textContent.trim())).pop();
          if (opt10) opt10.click();
        })()""")
        time.sleep(0.6)
        cdp.ev("""document.dispatchEvent(new KeyboardEvent("keydown", {key:"Escape", bubbles:true}))""")
        time.sleep(0.6)
        bar2 = cdp.ev("""[...document.querySelectorAll("button")].filter(b=>b.offsetParent&&/Seedance|·\\s*\\d+s/.test(b.innerText||"")).map(b=>b.innerText.replace(/\\s+/g," ").trim())""")
        print("  updated video mode bar:", bar2, flush=True)


def run_one_clip_on_tab(cdp: db.TabCDP, ep_key: str, clip_name: str, prompt: str, out: Path, seen_md5s: set[str]) -> int:
    known = {x["vid"] for x in db.get_vids(cdp)}
    print(f"\n=== [{ep_key.upper()}] {clip_name} (known={len(known)}) ===", flush=True)
    pre_q = len(db.QUOTA_RE.findall(cdp.ev("document.body.innerText") or ""))
    db.send_chat(cdp, prompt)
    print("  sent prompt, waiting for parameter confirmation / start...", flush=True)

    need_confirm = False
    started_gen = False
    for _ in range(18):
        time.sleep(5)
        full = cdp.ev("document.body.innerText") or ""
        tail = full[-900:]
        if len(db.QUOTA_RE.findall(full)) > pre_q:
            print("  ⏸ 该账号今日免费视频额度已用完", flush=True)
            return 4
        if "确认后我再开始生成视频" in tail or "参数确认" in tail[-500:] or "确认后" in tail[-400:]:
            need_confirm = True
            break
        if "视频生成好后，我会主动发送给你" in tail or "正在为你生成视频" in tail or "视频生成中" in tail:
            started_gen = True
            break
        cur = [x for x in db.get_vids(cdp) if x["vid"] not in known]
        if cur:
            if db.download_vid(cur[-1]["vm"], out, seen_md5s):
                return 0
            known.add(cur[-1]["vid"])

    if not need_confirm and not started_gen:
        print("  ⏸ 豆包未调起视频生成工具（今日免费视频额度已满或未到刷新点），切下一号/收工", flush=True)
        return 4

    if need_confirm:
        time.sleep(2.5)
        print("  replying 确认...", flush=True)
        db.send_chat(cdp, "确认")
        # Verify within 45s that Doubao actually launched the Seedance video task (not text/code hallucination when rolling quota isn't unlocked yet)
        real_task = False
        for _ in range(9):
            time.sleep(5)
            full2 = cdp.ev("document.body.innerText") or ""
            tail2 = full2[-900:]
            if len(db.QUOTA_RE.findall(full2)) > pre_q:
                print("  ⏸ 该账号今日免费视频额度已用完", flush=True)
                return 4
            if "已生成代码" in tail2[-500:]:
                print("  ⏸ 豆包未触发真实 Seedance 任务（出现『已生成代码』伪回复，滚动额度尚未解锁），收工待解锁", flush=True)
                return 4
            if "视频生成好后，我会主动发送给你" in tail2[-500:] or db.get_vids(cdp):
                real_task = True
                break
            has_block = cdp.ev("""Boolean(document.querySelector("[class*=block-video],[class*=video-card],[class*=generating]"))""")
            if has_block:
                real_task = True
                break
        if not real_task:
            tail2 = (cdp.ev("document.body.innerText") or "")[-500:]
            if "完成后会交付给你" in tail2 or "视频生成的具体时长" in tail2:
                print("  ⏸ 豆包仅返回纯文本伪确认（24h 滚动额度尚未到昨日使用时刻），收工待解锁", flush=True)
                return 4

    end = time.time() + 1000
    polls = 0
    while time.time() < end:
        time.sleep(15)
        polls += 1
        if polls % 12 == 0:
            cdp.call("Page.reload")
            time.sleep(6)
        cdp.ev("if (document.body) window.scrollTo(0, document.body.scrollHeight)")
        full = cdp.ev("document.body.innerText") or ""
        tail = full[-900:]
        if len(db.QUOTA_RE.findall(full)) > pre_q:
            print("  ⏸ 该账号今日免费视频额度已用完", flush=True)
            return 4
        if db.FAIL_RE.search(tail[-350:]):
            print("  ✗ 生成失败:", tail[-250:].replace("\n", " "), flush=True)
            return 6
        cur = [x for x in db.get_vids(cdp) if x["vid"] not in known]
        if cur:
            if db.download_vid(cur[-1]["vm"], out, seen_md5s):
                return 0
            known.add(cur[-1]["vid"])
    return 9


def main() -> int:
    targets = sys.argv[1:] or ["vs1", "vm1"]
    acc_idx = 0

    for ep_key in targets:
        cfg = EPISODES[ep_key]
        proj = REPO / "projects" / cfg["pid"]
        raw_dir = proj / "assets/raw"
        pr_dir = proj / "assets/prompts"
        raw_dir.mkdir(parents=True, exist_ok=True)
        pr_dir.mkdir(parents=True, exist_ok=True)

        seen_md5s = {
            hashlib.md5(p.read_bytes()).hexdigest()
            for p in raw_dir.glob("part*.mp4")
            if p.is_file() and p.stat().st_size > 200_000
        }

        for clip_name, prompt in cfg["clips"]:
            (pr_dir / f"{clip_name}.txt").write_text(prompt, encoding="utf-8")
            out = raw_dir / f"{clip_name}.mp4"
            if out.exists() and out.stat().st_size > 200_000:
                print(f"→ [{ep_key}] {clip_name} already exists, skip", flush=True)
                continue

            while acc_idx < len(ACCOUNTS):
                tab_id, acc_label = ACCOUNTS[acc_idx]
                print(f"\n>>> Trying {acc_label} ({tab_id}) for {ep_key}/{clip_name} <<<", flush=True)
                cdp = db.connect(tab_id)
                try:
                    start_video_10s_916(cdp)
                    rc = run_one_clip_on_tab(cdp, ep_key, clip_name, prompt, out, seen_md5s)
                finally:
                    cdp.close()

                if rc == 0:
                    time.sleep(4)
                    break
                elif rc == 4:
                    acc_idx += 1
                    continue
                elif rc == 6:
                    # Retry once in a fresh chat on same account
                    print("  ↻ retrying once in fresh chat...", flush=True)
                    cdp = db.connect(tab_id)
                    try:
                        start_video_10s_916(cdp)
                        rc2 = run_one_clip_on_tab(cdp, ep_key, clip_name, prompt, out, seen_md5s)
                    finally:
                        cdp.close()
                    if rc2 == 0:
                        break
                    elif rc2 == 4:
                        acc_idx += 1
                        continue
                    else:
                        return rc2
                else:
                    return rc

            if acc_idx >= len(ACCOUNTS) and not (out.exists() and out.stat().st_size > 200_000):
                print("\n⏸ 两个豆包账号今日免费视频额度均已耗尽（或尚未到刷新时间），优雅停机！", flush=True)
                return 4

    print("\n🎉 Requested Vietnamese episodes raw clips complete!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
