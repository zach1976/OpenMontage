#!/usr/bin/env python3
"""Resumable Google Flow 6x8s runner for approved Vietnamese single-presenter episodes (V01-V15).

All Mandarin lines are pre-sanitized against Veo 3's strict audio-safety hyperbole filter
(no '保命', '怀疑人生', '杀手锏', '上瘾', '晕', etc.).

Usage:
    FLOW_PORT=9222 FLOW_TAB=<TAB_ID> FLOW_ACCOUNT=th|vn python3 -u scripts/flow_run_viet_single.py v01
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FC = REPO / "projects/_shared/flow_live/flow_cdp.py"
MIN_CREDITS = 10

FLOW_SPECS = {
    "v01": {
        "pid": "viet-1000-01-coffee-order",
        "char": (
            "Vertical 9:16 single-shot medium close-up of a sunny, friendly 24-year-old Saigon Vietnamese woman "
            "with warm honey skin, natural straight black shoulder-length hair, wearing a cream linen short-sleeve shirt, "
            "sitting at an outdoor Ho Chi Minh City street café wooden table with a Vietnamese metal phin iced milk coffee and blurred yellow French shophouses behind her. "
            "Keep the exact same woman, hair, cream linen shirt, and Saigon street café background as the attached reference image. "
            "Natural daylight bokeh, handheld smartphone vlog realism. "
            "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic female voice, NO background music, exact lip-sync."
        ),
        "hook": 'Action: She gestures warmly toward the iced phin coffee on the wooden table with a bright friendly smile. Speech (clear natural Mandarin): "去越南喝滴漏咖啡怎么点单最地道？记住这四句，进店直接用！"',
        "cards": [
            'Action: She raises one finger with a warm inviting smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Cà phê sữa đá，" pause 0.4s, then Mandarin "冰奶咖！去越南咖啡店必点的国民招牌。"',
            'Action: She raises two fingers and makes a tiny pinch gesture with a friendly grin. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Ít đường，" pause 0.4s, then Mandarin "少糖！越南咖啡默认放很多炼乳，喜欢微甜就加这句。"',
            'Action: She raises three fingers and nods warmly toward the glass on the table. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Ít đá，" pause 0.4s, then Mandarin "少冰！正常冰几乎大半杯都是冰块，说这句口感更浓郁。"',
            'Action: She raises four fingers and makes a cheerful takeaway hand gesture. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Mang về，" pause 0.4s, then Mandarin "打包带走！赶时间逛下一个景点，店员直接帮你打包好。"',
        ],
        "outro": 'Action: She smiles warmly, nods, and gives a friendly wave toward the camera. Speech (clear natural Mandarin): "这四句越南点咖啡实用口语学会了吗？点个收藏，去越南喝咖啡直接用！"',
    },
    "v02": {
        "pid": "viet-1000-02-grab-taxi",
        "char": (
            "Vertical 9:16 single-shot medium close-up of a sunny, friendly 27-year-old Ho Chi Minh City Vietnamese man "
            "with warm tan skin, neat short black hair, wearing a light olive-green linen short-sleeve shirt, "
            "standing on a bright Saigon sidewalk with white and green taxis and scooters softly blurred behind him. "
            "Keep the exact same man, hair, olive-green shirt, and Saigon street background as the attached reference image. "
            "Natural daylight bokeh, handheld smartphone vlog realism. "
            "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic male voice, NO background music, exact lip-sync."
        ),
        "hook": 'Action: He gestures casually toward the taxis behind him with a friendly smile. Speech (clear natural Mandarin): "去越南打车怎么和司机沟通最清楚？记住这四句，上车直接用！"',
        "cards": [
            'Action: He raises one finger, then points straight ahead down the street with a warm smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Đi thẳng，" pause 0.4s, then Mandarin "一直往前开！过路口往前一指说这句，方向特别清楚。"',
            'Action: He raises two fingers, then gestures gently to the left with an easy grin. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Rẽ trái，" pause 0.4s, then Mandarin "往左转！快到路口提前说这句，轻松准确拐进小巷。"',
            'Action: He raises three fingers and taps downward lightly toward the curb. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Cho xuống đây，" pause 0.4s, then Mandarin "就在这里下车！胡志明单行道很多，看到门口提前说这句。"',
            'Action: He raises four fingers and gives a relaxed generous wave with a warm grin. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Khỏi thối，" pause 0.4s, then Mandarin "不用找零了！差一两千越南盾零头，大方说这句很地道。"',
        ],
        "outro": 'Action: He smiles warmly, nods, and gives a friendly wave toward the camera. Speech (clear natural Mandarin): "这四句越南打车常用语学会了吗？收藏起来，去越南打车直接用！"',
    },
    "v03": {
        "pid": "viet-1000-03-bargain",
        "char": (
            "Vertical 9:16 single-shot medium close-up of the exact same cheerful 23-year-old Hanoi Vietnamese university woman "
            "from the attached reference image (warm skin tone, neat low ponytail, light blue-and-white striped T-shirt with khaki crossbody strap), "
            "standing in front of the same Hanoi Old Quarter woven rattan craft market stall. "
            "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic female voice, NO background music, exact lip-sync."
        ),
        "hook": 'Action: She gestures toward the woven craft market stall behind her with a cheerful smile. Speech (clear natural Mandarin): "去越南市场买伴手礼怎么讲价最礼貌？记住这四句轻松省预算！"',
        "cards": [
            'Action: She raises one finger with a gentle playful shake of her head. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Mắc quá，" pause 0.4s, then Mandarin "有点贵啦！听到报价笑着说这句，礼貌又不伤和气。"',
            'Action: She raises two fingers with a sweet friendly smile. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Bớt chút đi，" pause 0.4s, then Mandarin "便宜一点吧！语气亲切温和一点，摊主阿姨很好说话。"',
            'Action: She raises two fingers on both hands cheerfully. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Mua hai cái bớt không，" pause 0.4s, then Mandarin "买两个能优惠吗？和朋友拼两件伴手礼最容易讲价。"',
            'Action: She raises four fingers and gives a polite thankful nod. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Thôi cảm ơn nhé，" pause 0.4s, then Mandarin "那先谢谢啦！礼貌微笑准备离开，老板往往会主动给你优惠。"',
        ],
        "outro": 'Action: She smiles brightly and waves warmly toward the camera. Speech (clear natural Mandarin): "这四句越南逛市集实用口语学会了吗？点个收藏，去越南直接用！"',
    },
    "v04": {
        "pid": "viet-1000-04-yummy-pho",
        "char": (
            "Vertical 9:16 single-shot medium close-up of the exact same warm 26-year-old Vietnamese man "
            "from the attached reference image (warm tan skin, short neat black hair, dark navy polo shirt), "
            "sitting at the same traditional Saigon beef pho shop wooden table with a steaming bowl of pho with basil and lime in front of him. "
            "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic male voice, NO background music, exact lip-sync."
        ),
        "hook": 'Action: He gestures happily toward the steaming bowl of pho in front of him. Speech (clear natural Mandarin): "去越南吃河粉法棍，本地人怎么夸老板手艺好？记住这四句超地道！"',
        "cards": [
            'Action: He raises one finger and gives a warm thumbs-up. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Ngon quá，" pause 0.4s, then Mandarin "太好吃了！喝第一口鲜甜河粉汤说这句，老板特别开心。"',
            'Action: He raises two fingers with an enthusiastic grin. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Đỉnh của chóp，" pause 0.4s, then Mandarin "味道太棒了！遇到惊艳的街边老店，用这句夸赞特别地道。"',
            'Action: He raises three fingers with a satisfied smile. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Nghiện luôn，" pause 0.4s, then Mandarin "越吃越喜欢！酥脆法棍配冰咖啡，好吃到天天都想来。"',
            'Action: He raises four fingers and nods warmly. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Ăn hoài không ngán，" pause 0.4s, then Mandarin "怎么吃都不腻！越南菜清爽可口，对店主说这句最走心。"',
        ],
        "outro": 'Action: He smiles warmly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南美食夸赞口语记住了吗？点个收藏，去越南探店直接用！"',
    },
    "v05": {
        "pid": "viet-1000-05-praise-cute",
        "char": (
            "Vertical 9:16 single-shot medium close-up of the exact same sweet 22-year-old Saigon Vietnamese woman "
            "from the attached reference image (warm honey skin, long black hair in a low ponytail, pastel butter-yellow short-sleeve top), "
            "standing in the same Ho Chi Minh City evening craft market with warm string lights softly blurred behind her. "
            "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic female voice, NO background music, exact lip-sync."
        ),
        "hook": 'Action: She smiles brightly toward the camera in the warm evening market light. Speech (clear natural Mandarin): "在越南逛街探店，本地女生最常用的四句夸赞口语，一学就会！"',
        "cards": [
            'Action: She raises one finger with a sweet delighted smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Dễ thương quá，" pause 0.4s, then Mandarin "好可爱呀！逛市集看到精致小饰品，越南女生最爱说这句。"',
            'Action: She raises two fingers with a cheerful complimenting gesture. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Xinh xỉu，" pause 0.4s, then Mandarin "太漂亮啦！这是西贡年轻人常用的流行词，夸人穿搭很讨喜。"',
            'Action: She raises three fingers and gives an approving nod. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Đẹp xuất sắc，" pause 0.4s, then Mandarin "美到满分！试穿新衣服特别合身时，用这句夸赞很有诚意。"',
            'Action: She raises four fingers with a decisive cheerful smile. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Chốt đơn luôn，" pause 0.4s, then Mandarin "直接买单拿下！遇到喜欢的衣服不纠结，对店员说这句就行。"',
        ],
        "outro": 'Action: She smiles sweetly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南逛街实用口语学会了吗？点个收藏，去胡志明逛街直接用！"',
    },
    # ── 2026-12-18 Claude 排的 V06–V10（固定角色越男/越女；越南语台词全部是 viet1000 词库例句的原文子串，
    #    逐句核对记录在各集 script_seed.json 的 viet_check）──
    "v06": {
        "pid": "viet-1000-06-hotel-checkin",
        "char": (
            "Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese woman "
            "from the attached reference image (natural black hair in a low ponytail, small silver stud earrings, light mint-green short-sleeve button shirt), "
            "standing beside the same bright Ho Chi Minh City hotel lobby reception desk with cream marble, potted plants and warm pendant lamps softly blurred behind her. "
            "CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic female voice, NO background music, exact lip-sync."
        ),
        "hook": 'Action: She gestures toward the hotel reception desk behind her with a friendly smile. Speech (clear natural Mandarin): "在越南住酒店怎么跟前台沟通？记住这四句，入住退房都好用！"',
        "cards": [
            'Action: She raises one finger with a polite warm smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Tôi đã đặt phòng trước，" pause 0.4s, then Mandarin "我提前订好房间了！到前台先说这句，再把护照递过去。"',
            'Action: She raises two fingers and smiles curiously at the camera. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Mật khẩu Wi-Fi là gì，" pause 0.4s, then Mandarin "无线网密码是多少？办完入住顺口问一句。"',
            'Action: She raises three fingers with a cheerful smile. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Bữa sáng mấy giờ，" pause 0.4s, then Mandarin "早餐几点？越南酒店早餐常有河粉，可别错过。"',
            'Action: She raises four fingers and taps her wrist as if checking the time. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Mấy giờ phải trả phòng，" pause 0.4s, then Mandarin "几点必须退房？问清楚时间，最后一天安排更从容。"',
        ],
        "outro": 'Action: She smiles warmly, nods, and waves toward the camera. Speech (clear natural Mandarin): "这四句越南住酒店口语学会了吗？点个收藏，去越南入住直接用！"',
    },
    "v07": {
        "pid": "viet-1000-07-feel-unwell",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese man from the attached reference image (short neat black hair, light heather-grey crew-neck T-shirt), standing in front of the same small Ho Chi Minh City street pharmacy counter with white medicine shelves and a glowing green cross light box softly blurred behind him. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic male voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: He looks toward the camera with a calm, reassuring expression. Speech (clear natural Mandarin): "在越南身体不舒服，到药店怎么说清楚？记住这四句就够了。"',
        "cards": [
            'Action: He raises one finger and looks around as if searching the street. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Nhà thuốc ở đâu，" pause 0.4s, then Mandarin "药店在哪里？路上找不到药店，就问路人这句。"',
            'Action: He raises two fingers and places a hand gently on his chest. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Tôi không khỏe，" pause 0.4s, then Mandarin "我不太舒服！进药店先说这句，店员会过来帮你。"',
            'Action: He raises three fingers, then lightly touches his forehead. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Tôi bị đau đầu，" pause 0.4s, then Mandarin "我头疼！边说边指一指额头，店员马上就明白。"',
            'Action: He raises four fingers, then gently rests a hand on his stomach. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Tôi bị đau bụng，" pause 0.4s, then Mandarin "我肚子疼！吃坏东西的时候说这句，再指一指肚子。"',
        ],
        "outro": 'Action: He smiles warmly and gives a friendly wave toward the camera. Speech (clear natural Mandarin): "这四句越南买药口语记住了吗？点个收藏，出门在外用得上！"',
    },
    "v08": {
        "pid": "viet-1000-08-rainy-day",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese woman from the attached reference image (long straight black hair worn down, plain white T-shirt under a translucent light-blue plastic raincoat), standing under the same metal shop awning on a rainy Saigon street, with the wet shiny road, light rain, and passing scooters softly blurred behind her. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic female voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: She glances up at the sky from under the shop awning, then smiles at the camera. Speech (clear natural Mandarin): "越南的天气说变就变！一天里的四种天气，用越南语这样说。"',
        "cards": [
            'Action: She raises one finger with a bright happy smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Hôm nay thời tiết rất đẹp，" pause 0.4s, then Mandarin "今天天气真好！早上出门天很蓝，就用这句打招呼。"',
            'Action: She raises two fingers and points up toward the sky. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Trời nhiều mây，" pause 0.4s, then Mandarin "云好多呀！西贡雨季的下午，天一下子就阴了。"',
            'Action: She raises three fingers and holds out her palm toward the falling rain. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Trời mưa rất to，" pause 0.4s, then Mandarin "雨下得好大！雨季来一阵大雨，大家都在屋檐下躲雨。"',
            'Action: She raises four fingers and looks up with a delighted smile. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Có cầu vồng rất đẹp，" pause 0.4s, then Mandarin "有彩虹，好美！雨停了抬头看看，说不定就能看到。"',
        ],
        "outro": 'Action: She smiles warmly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南天气口语学会了吗？点个收藏，雨季去越南也能聊！"',
    },
    "v09": {
        "pid": "viet-1000-09-pay-money",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese man from the attached reference image (short neat black hair, dark forest-green short-sleeve button shirt, holding a smartphone in one hand), standing at the same bright Ho Chi Minh City convenience store checkout counter with snack shelves and drink fridges softly blurred behind him. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic male voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: He holds up his phone and smiles at the camera at the shop counter. Speech (clear natural Mandarin): "在越南付钱怎么说？现金、刷卡、手机转账，这四句都用得上！"',
        "cards": [
            'Action: He raises one finger with a questioning look. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Máy ATM ở đâu，" pause 0.4s, then Mandarin "ATM机在哪里？现金不够了，就用这句问店员。"',
            'Action: He raises two fingers with a polite smile. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Có nhận thẻ tín dụng không，" pause 0.4s, then Mandarin "可以刷信用卡吗？结账前先问一句。"',
            'Action: He raises three fingers and taps his phone screen. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Có thể chuyển qua Momo không，" pause 0.4s, then Mandarin "能用Momo转账吗？越南人常用的手机支付。"',
            'Action: He raises four fingers and nods politely. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Xin cho tôi biên lai，" pause 0.4s, then Mandarin "请给我收据！付完钱要一张收据，方便对账。"',
        ],
        "outro": 'Action: He smiles warmly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南付钱口语学会了吗？点个收藏，去越南买东西直接用！"',
    },
    "v10": {
        "pid": "viet-1000-10-lost-help",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese woman from the attached reference image (long straight black hair worn down, cream knit cardigan over a light beige dress, brown leather crossbody bag, holding a smartphone), standing on the same tree-lined lakeside path at Hoan Kiem Lake in Hanoi, with the calm lake water and old banyan trees softly blurred behind her in warm late-afternoon light. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic female voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: She looks at her phone, then up at the camera with a calm smile. Speech (clear natural Mandarin): "在越南迷路了别慌！向路人求助，记住这四句就够了。"',
        "cards": [
            'Action: She raises one finger with a slightly embarrassed smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Tôi bị lạc rồi，" pause 0.4s, then Mandarin "我迷路了！先把情况说清楚，越南人一般都很热心。"',
            'Action: She raises two fingers and holds her phone out toward the camera. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Bạn có thể giúp tôi không，" pause 0.4s, then Mandarin "你能帮帮我吗？说完把手机地图给对方看。"',
            'Action: She raises three fingers and makes a gentle slow-down gesture with her hand. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Bạn nói chậm hơn được không，" pause 0.4s, then Mandarin "你能说慢一点吗？听不清的时候用这句。"',
            'Action: She raises four fingers, then places her hands together with a grateful smile. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Cảm ơn bạn rất nhiều，" pause 0.4s, then Mandarin "非常感谢你！最后笑着道个谢，对方也会很开心。"',
        ],
        "outro": 'Action: She smiles warmly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南问路求助口语学会了吗？点个收藏，出门在外直接用！"',
    },
    "v11": {
        "pid": "viet-1000-11-miss-remember",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese man from the attached reference image (short neat black hair, navy-blue polo shirt, holding a smartphone in one hand), standing on the same small Ho Chi Minh City apartment balcony with potted green plants and warm golden-hour city rooftops softly blurred behind him. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic male voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: He glances at his phone, then looks up at the camera with a warm thoughtful smile. Speech (clear natural Mandarin): "越南人说想你和记得，用的竟然是同一个字！这四句一听就懂。"',
        "cards": [
            'Action: He raises one finger with a gentle, slightly homesick smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Tôi nhớ gia đình，" pause 0.4s, then Mandarin "我想家了！这里的 nhớ，是想念。"',
            'Action: He raises two fingers and lifts his phone near his ear with a playful grin. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Nhớ thì gọi điện cho anh nhé，" pause 0.4s, then Mandarin "想我了就给我打电话哦！男生对女朋友常这样说。"',
            'Action: He raises three fingers and mimes drinking from a glass with a caring look. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Nhớ uống nhiều nước，" pause 0.4s, then Mandarin "记得多喝水！放在句首，nhớ 就变成了记得。"',
            'Action: He raises four fingers, then mimes turning a key in a door lock. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Ra ngoài nhớ khóa cửa，" pause 0.4s, then Mandarin "出门记得锁门！家里长辈天天这样叮嘱。"',
        ],
        "outro": 'Action: He smiles warmly and waves toward the camera. Speech (clear natural Mandarin): "一个 nhớ，既是想念也是记得，学会了吗？点个收藏慢慢练！"',
    },
    "v12": {
        "pid": "viet-1000-12-awkward",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese woman from the attached reference image (natural black hair in a neat low ponytail, soft pink short-sleeve blouse, small tote bag on her shoulder), standing at the entrance of the same bright modern Ho Chi Minh City café-office with wooden tables, laptops and green plants softly blurred behind her. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic female voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: She covers her mouth briefly with an embarrassed laugh, then smiles at the camera. Speech (clear natural Mandarin): "在越南遇到尴尬的时候，越南人竟然这样说！记住这四句。"',
        "cards": [
            'Action: She raises one finger and scratches her cheek with a shy embarrassed smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Tôi ngượng ngùng vì mắc lỗi，" pause 0.4s, then Mandarin "我犯了错，好尴尬！做错事时这样说。"',
            'Action: She raises two fingers and briefly hides her face behind her hand, then peeks out laughing. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Rất xấu hổ，" pause 0.4s, then Mandarin "好难为情！脸一红，就说这一句。"',
            'Action: She raises three fingers and gives a small apologetic bow. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Xin lỗi, tôi đến muộn，" pause 0.4s, then Mandarin "不好意思，我迟到了！进门先说这句，气氛马上缓和。"',
            'Action: She raises four fingers, then gives a reassuring wave of her hand with a kind smile. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Không sao, đừng lo，" pause 0.4s, then Mandarin "没关系，别担心！朋友尴尬的时候，用这句帮他解围。"',
        ],
        "outro": 'Action: She smiles brightly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南语尴尬时刻学会了吗？点个收藏，下次就不慌了！"',
    },
    "v13": {
        "pid": "viet-1000-13-tired-work",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese man from the attached reference image (short neat black hair, light-blue office dress shirt with sleeves rolled up, lanyard ID badge), sitting at the same modern Ho Chi Minh City office desk in the evening with a laptop, a coffee cup and city lights through the window softly blurred behind him. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic male voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: He stretches his arms with a tired but friendly smile, then looks at the camera. Speech (clear natural Mandarin): "越南打工人下班后，累了只说这几句。记住这四句，同事都会懂你。"',
        "cards": [
            'Action: He raises one finger and rubs his shoulder with a tired sigh and a smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Làm việc cả ngày, rất mệt mỏi，" pause 0.4s, then Mandarin "上了一整天班，好累！mệt mỏi 就是累。"',
            'Action: He raises two fingers and gently presses his temples. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Gần đây tôi rất căng thẳng vì công việc，" pause 0.4s, then Mandarin "最近工作压力好大！"',
            'Action: He raises three fingers and takes a slow calm breath with his hands open. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Bình tĩnh lại, cố gắng thư giãn，" pause 0.4s, then Mandarin "冷静一下，放松点！同事压力大时，这样安慰他。"',
            'Action: He raises four fingers and leans back in his chair with a relaxed happy smile. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Tôi cảm thấy rất thư giãn sau khi massage，" pause 0.4s, then Mandarin "按摩完感觉好放松！"',
        ],
        "outro": 'Action: He smiles warmly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南打工人口语学会了吗？点个收藏，累了就说出来！"',
    },
    "v14": {
        "pid": "viet-1000-14-annoyed",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese woman from the attached reference image (long straight black hair worn down, mustard-yellow short-sleeve T-shirt, small white motorbike helmet held under one arm), standing on the same busy Ho Chi Minh City sidewalk at rush hour with crowded scooters and traffic softly blurred behind her. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic female voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: She glances back at the busy traffic with a playful frown, then smiles at the camera. Speech (clear natural Mandarin): "越南人一烦起来，先冒出这几句！记住这四句，一听就知道对方不高兴了。"',
        "cards": [
            'Action: She raises one finger and covers one ear with a playful annoyed face. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Tôi bực mình vì tiếng ồn，" pause 0.4s, then Mandarin "噪音吵得我好烦！bực mình 就是心烦。"',
            'Action: She raises two fingers and gestures toward the traffic behind her with a sigh. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Tôi bực bội vì kẹt xe，" pause 0.4s, then Mandarin "堵车堵得好烦躁！西贡下班高峰，人人都会说。"',
            'Action: She raises three fingers and makes a gentle calming gesture with a soft smile. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Đừng tức giận với tôi，" pause 0.4s, then Mandarin "别生我的气嘛！tức giận 就是生气。"',
            'Action: She raises four fingers and shakes her head firmly but kindly. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Tôi ghét nói dối，" pause 0.4s, then Mandarin "我讨厌说谎！ghét 就是讨厌。"',
        ],
        "outro": 'Action: She smiles warmly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南语情绪口语学会了吗？点个收藏，听懂越南朋友的心情！"',
    },
    "v15": {
        "pid": "viet-1000-15-add-friend",
        "char": (
            'Vertical 9:16 single-shot medium close-up of the exact same friendly young Vietnamese man from the attached reference image (short neat black hair, plain black crew-neck T-shirt, holding a smartphone), sitting at the same cozy Hanoi café table with an iced coffee glass, string lights and brick wall softly blurred behind him. CRITICAL: STRICTLY NO on-screen text, NO subtitles, NO captions anywhere in the frame. Clear close-mic male voice, NO background music, exact lip-sync.'
        ),
        "hook": 'Action: He holds up his phone and smiles at the camera. Speech (clear natural Mandarin): "越南人加好友和拉黑，这样说！在越南交朋友，这四句都用得上。"',
        "cards": [
            'Action: He raises one finger and turns his phone toward the camera with a friendly smile. Speech (Mandarin + authentic Vietnamese): "第一句，" then clear Vietnamese "Bạn có thể kết bạn với tôi trên Zalo，" pause 0.4s, then Mandarin "可以在Zalo上加我好友！越南人都用它。"',
            'Action: He raises two fingers and taps his phone screen with a grin. Speech (Mandarin + authentic Vietnamese): "第二句，" then clear Vietnamese "Theo dõi tôi trên Instagram nhé，" pause 0.4s, then Mandarin "关注一下我的Instagram！theo dõi 就是关注。"',
            'Action: He raises three fingers and makes an inviting come-in gesture. Speech (Mandarin + authentic Vietnamese): "第三句，" then clear Vietnamese "Mời tôi vào nhóm chat đi，" pause 0.4s, then Mandarin "拉我进群聊吧！朋友约饭的时候常说这句。"',
            'Action: He raises four fingers and gives a calm, firm little shrug. Speech (Mandarin + authentic Vietnamese): "第四句，" then clear Vietnamese "Tôi đã chặn người này rồi，" pause 0.4s, then Mandarin "我已经把这个人拉黑了！chặn 就是拉黑。"',
        ],
        "outro": 'Action: He smiles warmly and waves toward the camera. Speech (clear natural Mandarin): "这四句越南社交口语学会了吗？点个收藏，在越南交朋友直接用！"',
    },
}


def fc(*args: str, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(FC), *args], capture_output=True, text=True, timeout=timeout)


def get_credits() -> int:
    r = fc("credits", timeout=60)
    if r.returncode != 0:
        # 2026-12-16：12-15 16:30 两个号都在这里 rc=1 静默退出（谷歌在转 cookie，页面没就绪）→ 刷新重试一次，并把原因打出来
        print("  读积分失败，刷新重试:", (r.stderr or r.stdout).strip()[-200:], flush=True)
        reload_current_flow_tab()
        time.sleep(5)
        r = fc("credits", timeout=60)
    if r.returncode != 0:
        print("  ✗ 读积分仍失败:", (r.stderr or r.stdout).strip()[-200:], flush=True)
        sys.exit(r.returncode)
    return int(json.loads(r.stdout.strip().splitlines()[-1])["credits"])


def reload_current_flow_tab():
    tab_id = os.environ.get("FLOW_TAB", "")
    if not tab_id:
        return
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import json,os,time,urllib.request,websocket;"
                "tabs=json.loads(urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('FLOW_PORT','9222')+'/json').read());"
                "t=next(x for x in tabs if x['id']==os.environ['FLOW_TAB']);"
                "ws=websocket.create_connection(t['webSocketDebuggerUrl'],timeout=20);"
                "ws.send(json.dumps({'id':1,'method':'Page.reload'}));ws.recv();ws.close();time.sleep(6)"
            ),
        ],
        check=False,
    )


def main() -> int:
    key = (sys.argv[1] if len(sys.argv) > 1 else "v01").lower()
    spec = FLOW_SPECS[key]
    if "__CHAR" in spec["char"]:
        raise SystemExit(f"{key} 的人物描述还没按定妆照写好（占位符未替换），不拍")
    pid = spec["pid"]
    proj = REPO / "projects" / pid
    flow_clips = proj / "assets/flow_clips"
    prompts = proj / "assets/flow_prompts"
    anchor = proj / "assets/raw/anchor.png"
    flow_clips.mkdir(parents=True, exist_ok=True)
    prompts.mkdir(parents=True, exist_ok=True)
    if not (anchor.exists() and anchor.stat().st_size > 20_000):
        raise SystemExit(f"Approved anchor missing: {anchor}")

    clips = (
        [("hook", f"{spec['char']} {spec['hook']} Generate video directly in 9:16 vertical format (720p, 8s).")]
        + [(f"c{i}", f"{spec['char']} {c} Generate video directly in 9:16 vertical format (720p, 8s).") for i, c in enumerate(spec["cards"], 1)]
        + [("outro", f"{spec['char']} {spec['outro']} Generate video directly in 9:16 vertical format (720p, 8s).")]
    )

    # 2026-12-19 用户：给演员的文案只写泰文/越南文原文，不给中文谐音。没拍的段里有谐音写法就拒绝提交（同 doubao_run_funny）
    sys.path.insert(0, str(REPO / "scripts"))
    import pron_prompt
    bad = [(n, pron_prompt.has_homophone(pr)) for n, pr in clips
           if not ((flow_clips / f"{n}.mp4").exists() and (flow_clips / f"{n}.mp4").stat().st_size > 200_000)
           and pron_prompt.has_homophone(pr)]
    if bad:
        print(f"⛔ {pid} 提示词里还有中文谐音写法，拒绝提交：{bad}", flush=True)
        return 5

    reload_current_flow_tab()

    acct = os.environ.get("FLOW_ACCOUNT", "")
    stf = Path.home() / ".cache/google_flow" / (f"video_state_{acct}.json" if acct else "video_state.json")
    st = json.loads(stf.read_text()) if stf.exists() else {}
    if st.get("ep") != pid:
        creds = get_credits()
        if creds < MIN_CREDITS:
            print(f"✗ Flow 积分不足（{creds} < {MIN_CREDITS}），优雅停机。", flush=True)
            return 4
        r = fc("new", timeout=90)
        if r.returncode != 0:
            print("  ✗ new project failed:", (r.stderr or r.stdout).strip()[-300:], flush=True)
            return r.returncode
        st = json.loads(stf.read_text()) if stf.exists() else {}
        st["ep"] = pid
        st["anchor_uploaded"] = False
        stf.write_text(json.dumps(st, ensure_ascii=False, indent=1))

    st = json.loads(stf.read_text()) if stf.exists() else {}
    if not st.get("anchor_uploaded"):
        r = fc("upload", str(anchor), timeout=120)
        if r.returncode != 0:
            print("  ✗ upload anchor failed:", (r.stderr or r.stdout).strip()[-300:], flush=True)
            return r.returncode
        st = json.loads(stf.read_text()) if stf.exists() else {}
        st["anchor_uploaded"] = True
        stf.write_text(json.dumps(st, ensure_ascii=False, indent=1))

    skipped = []
    for name, prompt in clips:
        out = flow_clips / f"{name}.mp4"
        if out.exists() and out.stat().st_size > 200_000:
            print(f"→ [{key}] {name} already done ({out.stat().st_size // 1024} KB), skip", flush=True)
            continue
        creds = get_credits()
        print(f"\n=== [{key}] {name} (credits={creds}) ===", flush=True)
        if creds < MIN_CREDITS:
            print(f"⏸ Flow 积分不足（{creds} < {MIN_CREDITS}），今日优雅停机！", flush=True)
            return 4
        pf = prompts / f"{name}.txt"
        pf.write_text(prompt, encoding="utf-8")
        for attempt in (1, 2):
            ra = fc("attach", str(anchor), timeout=60)
            print(f"  [try {attempt}] attach:", ra.stdout.strip(), ra.stderr.strip(), flush=True)
            if ra.returncode != 0:
                return ra.returncode
            rsnd = fc("send", str(pf), timeout=90)
            if rsnd.returncode != 0:
                print("  ✗ send failed:", rsnd.stderr.strip(), flush=True)
                return 6
            print("  sent", flush=True)
            rapp = fc("approve", timeout=120)
            print("  approve:", rapp.stdout.strip(), rapp.stderr.strip(), flush=True)
            if rapp.returncode != 0:
                return 6
            rw = fc("wait", "480", timeout=520)
            print("  wait:", rw.stdout.strip(), rw.stderr.strip(), flush=True)
            if rw.returncode == 0:
                break
            if rw.returncode == 6 and attempt == 1:
                print("  ↻ transient Flow error (0 credits deducted), reloading tab & retrying once...", flush=True)
                reload_current_flow_tab()
                continue
            if rw.returncode == 7:  # 2026-12-25：被判违规的段跳过，剩下的积分接着拍后面的段
                skipped.append(name)
                break
            return rw.returncode
        # 2026-12-13：不传 URL 时 save 会挑「第一个没记过的」，曾把 c1 存成 outro 并报错 → 一律用 wait 返回的那条
        if name in skipped:
            continue
        nv = ""
        try:
            nv = json.loads(rw.stdout.strip().splitlines()[-1]).get("new_video", "")
        except Exception:
            pass
        rs = fc("save", str(out), *( [nv] if nv else [] ), timeout=180)
        print("  save:", rs.stdout.strip(), rs.stderr.strip(), flush=True)
        if rs.returncode != 0:
            return rs.returncode
        time.sleep(4)

    if skipped:
        print(f"\n⚠️ {pid} 被 Flow 判违规没拍成：{skipped}，要改提示词", flush=True)
        return 0
    print(f"\n🎉 {pid} ALL 6 FLOW CLIPS COMPLETE!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
