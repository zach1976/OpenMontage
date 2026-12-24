# 可删除清单

> 格式见 [`zachs_app_base.md` §8.8](../zachs_app_base.md)。每天凌晨 4:00 定时任务读取本文件并删除到期条目。
> 2026-11-27 盘点：仓库 26 GB，其中 `projects/` 24 GB（renders 14.2 / composition 5.8 / assets 4.0）。
> `projects/` 不入 git，所以这里登记的路径都会被定时任务真的删掉 —— 只有能重新生成的才写时长。

| 路径 | 何时可删 | 说明 |
| --- | --- | --- |
| `projects/*/assets/segs/` | `older:14d` | ffmpeg 切好的底片分段（build_dialogue_live / build_catchphrase_live 等），重跑 build 脚本即重新生成 |
| `projects/*/review-frames/` | `older:30d` | 审片抽帧，可重新抽 |
| `projects/*/renders/` | `manual` | 各版本成片（14 GB），含已发布的底本；旧版本先备份到 Google Drive 再人工删，最新一版必须留（review.html 按路径读） |
| `projects/*/composition/public/` | `manual` | 渲染用素材拷贝（5.8 GB）；有 build 脚本的项目可重建，老项目可能是唯一副本 |
| `projects/*/assets/` | `manual` | 配音、配图、底片原件（4 GB），部分是付费/豆包额度生成的唯一来源 |
| `projects/*/snapshots/` | `manual` | 中间快照，用途未逐个核对 |
| `remotion-composer/public/series/` | `manual` | 老系列的渲染素材（1.6 GB），老片重渲要用 |
| `projects/_shared/broll/incoming/` | `older:7d` | 豆包出片的中转目录，入库后就删；残留的是入库失败的半成品 |
| `projects/_shared/broll/` | `manual` | 镜头库（原片 + 切好的镜头 + 索引），豆包额度换来的，不能自动删 |
| `projects/thai-cinema-03-mai-jing/assets/raw/part1.mp4` | `after:2026-12-12` | M3 已入库 1094，原始可灵片段（Whisper 已核） |
| `projects/thai-cinema-03-mai-jing/assets/raw/part2.mp4` | `after:2026-12-12` | 同上 |
| `projects/thai-cinema-03-mai-jing/assets/raw/part3.mp4` | `after:2026-12-12` | 同上 |
| `projects/thai-cinema-03-mai-jing/qa_frames/` | `after:2026-12-12` | M3 QA 抽帧，审完了 |
| `projects/thai-cinema-03-mai-jing/renders/thai_cinema_03_mai_jing_v1.mp4` | `after:2026-12-12` | 旧版（顶部栏压头发、系统字体），入库的是 v3 |
| `projects/thai-cinema-03-mai-jing/renders/thai_cinema_03_mai_jing_v2.mp4` | `after:2026-12-12` | 旧版（系统字体），入库的是 v3 |
| projects/thai-cinema-04-kit-teung/renders/thai_cinema_04_kit_teung_v1.mp4 | after:2026-12-13 | M4 v1（封面盖脸、邮票遮罩错），入库的是 v2 |
| projects/thai-cinema-04-kit-teung/qa_frames | after:2026-12-13 | M4 QA 抽帧 |
| projects/thai-1000-14-yummy/qa_frames | after:2026-12-13 | Ep14 QA 抽帧 |
| projects/thai-1000-15-awkward/qa_frames | after:2026-12-13 | Ep15 QA 抽帧 |
| projects/thai-1000-15-awkward/renders/thai_1000_15_awkward_v1.mp4 | after:2026-12-13 | Ep15 v1（第 4 段旧版发音含糊），入库的是 v2 |
| projects/thai-1000-15-awkward/assets/raw/clip4_take1.mp4 | after:2026-12-13 | Ep15 第 4 段旧版素材 |
| projects/viet-song-old-letter/renders/viet_song_old_letter_v1.mp4 | after:2026-12-13 | 旧信纸 v1（标题卡挡人），入库的是 v3 |
| projects/viet-song-old-letter/renders/viet_song_old_letter_v2.mp4 | after:2026-12-13 | 旧信纸 v2（249MB，挡男主），入库的是 v3 |
| projects/viet-song-old-letter/qa_frames | after:2026-12-13 | 旧信纸 QA 抽帧 |
| projects/thai-cinema-01-po-laeo/renders/thai_cinema_01_po_laeo_v1.mp4 | after:2026-12-13 | M1 v1（漏拷字体回落系统字体），已更新入库 v2 (#1091) |
| projects/thai-cinema-02-ya-pai/renders/thai_cinema_02_ya_pai_v1.mp4 | after:2026-12-13 | M2 v1（漏拷字体回落系统字体），已更新入库 v2 (#1093) |
| projects/thai-1000-13-cute-shop/renders/thai_1000_13_cute_shop_v1.mp4 | after:2026-12-13 | Ep13 v1（漏拷字体回落系统字体），已更新入库 v2 (#1092) |
| `projects/viet-1000-01-coffee-order/assets/flow_clips/*.mp4` | `after:2026-12-15` | V01 的 Flow 原始 6 段，已入库 1103 |
| `projects/viet-1000-01-coffee-order/renders/viet_1000_01_coffee_order_v1.mp4` | `after:2026-12-15` | V01 v1（c2 带 Flow 乱码字幕），入库的是 v2 |
| `projects/viet-cinema-01-nho-em/assets/raw/part*.mp4` | `after:2026-12-15` | VM1 豆包原始 3 段，已入库 1104 |
| `projects/viet-street-02-money-lost/renders/viet_street_02_money_lost_v1.mp4` | `after:2026-12-15` | VS2 v1（封面标题压脸、无片头旁白），已出 v2 |
| `projects/viet-street-02-money-lost/renders/viet_street_02_money_lost_v2.mp4` | `after:2026-12-15` | VS2 v2（片头旁白是 Yunjian，用户要更年轻），已出 v3 |
| `projects/viet-street-02-money-lost/renders/viet_street_02_money_lost_v3.mp4` | `after:2026-12-15` | VS2 v3（片头 Yunxi、封面神态不对），已出 v4 |
| `projects/thai-street-01-money-lost/renders/thai_street_01_money_lost_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-02-no-work-tomorrow/renders/thai_street_02_no_work_tomorrow_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-03-guy-plus-points/renders/thai_street_03_guy_plus_points_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-04-small-happiness/renders/thai_street_04_small_happiness_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-05-last-purchase/renders/thai_street_05_last_purchase_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-06-tourist-pet-peeves/renders/thai_street_06_tourist_pet_peeves_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-07-adult-breakdown/renders/thai_street_07_adult_breakdown_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-08-love-thailand/renders/thai_street_08_love_thailand_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-09-talk-to-younger-self/renders/thai_street_09_talk_to_younger_self_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-10-say-to-parents/renders/thai_street_10_say_to_parents_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-11-stranger-kindness/renders/thai_street_11_stranger_kindness_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/thai-street-12-heal-yourself/renders/thai_street_12_heal_yourself_v1.mp4` | `after:2026-12-15` | 无片头旁白旧版，已出 v2 入库 |
| `projects/viet-street-02-money-lost/renders/viet_street_02_money_lost_v4.mp4` | `after:2026-12-15` | VS2 v4，标题再下移后出 v5 |
| `projects/viet-street-02-money-lost/renders/viet_street_02_money_lost_v5.mp4` | `after:2026-12-15` | VS2 v5（字卡只有短词），已出 v6 |
| `projects/viet-street-02-money-lost/renders/viet_street_02_money_lost_v6.mp4` | `after:2026-12-15` | VS2 v6（片头定格、无逐词高亮），已出 v7 |
| `projects/thai-street-01-money-lost/renders/thai_street_01_money_lost_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-02-no-work-tomorrow/renders/thai_street_02_no_work_tomorrow_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-03-guy-plus-points/renders/thai_street_03_guy_plus_points_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-04-small-happiness/renders/thai_street_04_small_happiness_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-05-last-purchase/renders/thai_street_05_last_purchase_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-06-tourist-pet-peeves/renders/thai_street_06_tourist_pet_peeves_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-07-adult-breakdown/renders/thai_street_07_adult_breakdown_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-08-love-thailand/renders/thai_street_08_love_thailand_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-09-talk-to-younger-self/renders/thai_street_09_talk_to_younger_self_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-10-say-to-parents/renders/thai_street_10_say_to_parents_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-11-stranger-kindness/renders/thai_street_11_stranger_kindness_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/thai-street-12-heal-yourself/renders/thai_street_12_heal_yourself_v2.mp4` | `after:2026-12-15` | 定格片头版，已换 v3 快切片头 |
| `projects/viet-street-02-money-lost/assets/raw/part*.mp4` | `after:2026-12-15` | VS2 豆包原始 3 段，已入库 1109 |
| projects/viet-1000-02-grab-taxi/assets/flow_clips/ | after:2026-12-15 | V02 Flow 原片，已入库 1110 |
| projects/thai-street-02-no-work-tomorrow/assets/raw/ | after:2026-12-22 | 泰语街采原片（12-08 从可灵历史取回重渲），已入库 1106 |
| projects/thai-street-03-guy-plus-points/assets/raw/ | after:2026-12-22 | 同上，1107 |
| projects/thai-street-04-small-happiness/assets/raw/ | after:2026-12-22 | 同上，1108 |
| projects/thai-street-05-last-purchase/assets/raw/ | after:2026-12-22 | 同上，1082 |
| projects/thai-street-06-tourist-pet-peeves/assets/raw/ | after:2026-12-22 | 同上，1083 |
| projects/thai-street-07-adult-breakdown/assets/raw/ | after:2026-12-22 | 同上，1084 |
| projects/thai-street-08-love-thailand/assets/raw/ | after:2026-12-22 | 同上，1085 |
| projects/thai-street-09-talk-to-younger-self/assets/raw/ | after:2026-12-22 | 同上，1086 |
| projects/thai-street-10-say-to-parents/assets/raw/ | after:2026-12-22 | 同上，1087 |
| projects/thai-street-11-stranger-kindness/assets/raw/ | after:2026-12-22 | 同上，1088 |
| projects/thai-street-12-heal-yourself/assets/raw/ | after:2026-12-22 | 同上，1089 |
| projects/thai-street-07-adult-breakdown/renders/thai_street_07_adult_breakdown_v4.mp4 | after:2026-12-15 | 试渲中间版 |
| projects/thai-street-07-adult-breakdown/renders/thai_street_07_adult_breakdown_v5.mp4 | after:2026-12-15 | 试渲中间版 |
| projects/thai-street-07-adult-breakdown/renders/thai_street_07_adult_breakdown_v6.mp4 | after:2026-12-15 | 试渲中间版 |
| projects/thai-street-08-love-thailand/renders/thai_street_08_love_thailand_v4.mp4 | after:2026-12-15 | 中间版（泰语词内断行），v5 已入库 |
| projects/thai-street-09-talk-to-younger-self/renders/thai_street_09_talk_to_younger_self_v4.mp4 | after:2026-12-15 | 中间版（泰语词内断行），v5 已入库 |
| projects/thai-street-10-say-to-parents/renders/thai_street_10_say_to_parents_v4.mp4 | after:2026-12-15 | 中间版（泰语词内断行），v5 已入库 |
| projects/thai-street-11-stranger-kindness/renders/thai_street_11_stranger_kindness_v4.mp4 | after:2026-12-15 | 中间版（泰语词内断行），v5 已入库 |
| projects/thai-street-12-heal-yourself/renders/thai_street_12_heal_yourself_v4.mp4 | after:2026-12-15 | 中间版（泰语词内断行），v5 已入库 |
| `projects/thai-street-01-money-lost/renders/thai_street_01_money_lost_v3.mp4` | `after:2026-12-15` | 01 旧版，已换 v4 三人短版（1105） |
| `projects/thai-street-01-money-lost/assets/demucs_short` | `after:2026-12-22` | 01 v4 短版人声分离中间件（已改出 6 人版） |
| `projects/thai-street-01-money-lost/assets/demucs` | `after:2026-12-22` | 01 v5 人声分离中间件 |
| `projects/viet-street-03-day-off/assets/raw/part1_take1.mp4` | `after:2026-12-24` | VS3 part1 第一版（女生台词没说全），已重出 |
| `projects/thai-street-01-money-lost/renders/thai_street_01_money_lost_v4.mp4` | `after:2026-12-22` | 01 三人短版，已换 v5 六人版 |
| `projects/viet-street-03-day-off/assets/segs` | `after:2026-12-24` | VS3 渲染中间件（去水印分段/拼接），已入库 1113 |
| `projects/viet-street-03-day-off/assets/demucs` | `after:2026-12-24` | VS3 htdemucs 人声分离中间件 |
| `projects/viet-street-03-day-off/composition/public/video/broll.mp4` | `after:2026-12-24` | VS3 降噪后底片，可由 build_viet_street_vs3.py 重建 |
| `projects/viet-street-03-day-off/renders/viet_street_03_day_off_v1.mp4` | `after:2026-12-24` | VS3 v1（勾选不出现），v2 已入库 1113 |
| `projects/viet-street-04-small-joy/renders/viet_street_04_small_joy_v1.mp4` | `after:2026-12-24` | VS4 v1（邮票被遮罩打成棋盘格），v3 已入库 1114 |
| `projects/viet-street-04-small-joy/renders/viet_street_04_small_joy_v2.mp4` | `after:2026-12-24` | VS4 v2（邮戳压住原句），v3 已入库 1114 |
| `projects/viet-street-03-day-off/renders/viet_street_03_day_off_v2.mp4` | `after:2026-12-24` | VS3 v2（字小、无定格，被打回），已出 v4 |
| `projects/viet-street-03-day-off/renders/viet_street_03_day_off_v3.mp4` | `after:2026-12-24` | VS3 v3（第 3 张卡定格在下一位脸上），已出 v4 |
| `projects/viet-street-04-small-joy/renders/viet_street_04_small_joy_v3.mp4` | `after:2026-12-24` | VS4 v3（字小、无定格，被打回），已出 v5 |
| `projects/viet-street-04-small-joy/renders/viet_street_04_small_joy_v4.mp4` | `after:2026-12-24` | VS4 v4（邮戳看不见），已出 v5 |
| `projects/prawn-cannibal-202612/renders/prawn_cannibal_v1.mp4` | `older:14d` | 罗氏虾剪辑 v1（封面压住虾头，已被 v2 取代） |
| `projects/prawn-cannibal-202612/renders/prawn_cannibal_v2.mp4` | `older:14d` | 罗氏虾剪辑 v2（无歌版，已被 v3 配歌版取代） |
| `projects/prawn-cannibal-202612/renders/prawn_cannibal_v3.mp4` | `older:14d` | 配歌 v3（切点早一拍，已被 v4 取代） |
| `projects/prawn-cannibal-202612/renders/prawn_cannibal_v4.mp4` | `older:14d` | 配歌 v4（字幕靠近虾，已被 v5 取代） |
| projects/viet-street-04-small-joy/renders/viet_street_04_small_joy_v5.mp4 | after:2026-12-24 | VS4 被打回的 v5（卡片偏高），v6 取代 |
| projects/viet-street-04-small-joy/renders/viet_street_04_small_joy_v6.mp4 | after:2026-12-24 | VS4 v6（卡顶 1072 仍离脸近），v7 取代 |
| projects/thai-1000-23-double/assets/raw/clip3_take1.mp4 | after:2026-12-25 | Ep23 第3段旧拍（เบา 念成 bye bye） |
| projects/thai-1000-23-double/assets/raw/clip3_take2.mp4 | after:2026-12-25 | 同上第2次 |
| projects/thai-1000-23-double/assets/broll_v1_tmp.mp4 | after:2026-12-18 | Ep23 v1 渲染中间件 |
| projects/thai-1000-23-double/renders/thai_1000_23_double_v1.mp4 | after:2026-12-25 | Ep23 v1（开头标题卡挡下巴，已出 v2） |
| projects/thai-1000-21-unwell/assets/raw/clip3_take1.mp4 | 2026-12-20 | Ep21 第一次拍，เหนื่อย 发音存疑，已排重拍 |
| projects/thai-1000-21-unwell/assets/raw/clip4_take1.mp4 | 2026-12-20 | Ep21 第一次拍，อิ่ม 念成「爱因」，已排重拍 |
| `projects/_scratch_discard/` | `older:14d` | build_doubao_funny.py 等脚本不 rm、把旧中间产物/旧版成片挪到这里，过两周可删 |
| `projects/thai-1000-18-spicy/assets/demucs/` | `older:14d` | Ep18 htdemucs 分离中间产物，重跑 build_doubao_funny.py 即重建 |
| `projects/thai-1000-19-near/assets/demucs/` | `older:14d` | Ep19 同上 |
| `projects/thai-1000-20-hot/assets/demucs/` | `older:14d` | Ep20 同上 |
| `projects/thai-1000-21-unwell/assets/demucs/` | `older:14d` | Ep21 同上 |
| `projects/thai-1000-24-insult/assets/demucs/` | `older:14d` | Ep24 同上 |
| `projects/thai-1000-21-unwell/assets/raw/clip3_take1.mp4` | `manual` | Ep21 第 3 段弃用的旧拍，入库后可删 |
| `projects/thai-1000-21-unwell/assets/raw/clip4_take1.mp4` | `manual` | Ep21 第 4 段弃用的旧拍，入库后可删 |
| `projects/thai-1000-24-insult/renders/thai_1000_24_insult_v1.mp4` | `manual` | Ep24 v1（第 2、4 段漏了豆包自烧的字幕），待审的是 v2；v2 通过后可删 |
| `projects/_shared/source_rsu/ArUVU5rt7sA.mp4` | `manual` | 259 MB 兰实大学致辞原片下载缓存，系列共用。确认后续各集无需重渲、且原片已备份后再删 |
| `projects/_review/hfx_check_dummy_none.html` | `after:2026-12-19` | 2026-12-18 误生成的空审片页（0 条），无用 |
| `projects/viet-signboard-real-202612/renders/_v1_no_mascot/` | `manual` | 越南招牌识字 3 集无吉祥物旧版（2026-12-18 加吉祥物重渲前挪开，约 56 MB）；新版确认入库后可删 |
| `projects/_scratch_discard/pron_prompt_backup_1218/` | `after:2027-01-18` | 2026-12-18 改「不给谐音」提示词前的 doubao_clips.json / 两个批量脚本 / setup_stories_1218.py 备份（几十 KB） |
| `projects/viet-nickname-1219-01-casual/_old_assets/` | `after:2026-12-27` | 12-19 小名那集被打回前的横条照片/拼图封面和 v1、中间版渲染，v2 定稿后可删 |
| `projects/thai-book-jichu-18-phone/renders/_old/` | `after:2026-12-26` | 2026-12-19 机器过载渲染中断留下的半截 mp4 |
| `projects/thai-language-history/assets/sample/parts/` | `manual` | 《泰语是怎么来的？》分段渲染中间件（约 240 MB），`render.sh` 可重新生成；成片定稿后可删 |
| `projects/viet-language-origin/assets/sample/parts/` | `manual` | 《越南语是怎么来的？》分段渲染中间件，`render.sh` 可重新生成；成片定稿后可删 |
| `projects/viet-north-south/assets/sample/parts/` | `manual` | 南北差异片分段渲染中间件，成片审过后可删 |
| `projects/thai-regional-dialects/assets/source/` | `manual` | 泰语各地差异片的 CC BY 原始录音与人声分离中间件（约 260 MB），成片审过后可删 |
| `projects/viet-1000-06-hotel-checkin/renders/viet_1000_06_hotel_checkin_v1.mp4` | `after:2026-12-30` | V06 旧版（下半幅太暗），已由 v2 取代 |
| `projects/viet-1000-06-hotel-checkin/renders/viet_1000_06_hotel_checkin_v2.mp4` | `after:2026-12-30` | V06 旧版（标题卡遮下巴），已由 v3 取代 |
| `projects/viet-1000-07-feel-unwell/renders/viet_1000_07_feel_unwell_v1.mp4` | `after:2026-12-31` | V07 旧版（片尾吉祥物斗笠压字），已由 v2 取代 |
| `scripts/thai_letter_blend/.cache/` | `manual` | 拼音系列 Remotion 打包缓存（约 835 MB），可重建，不再重渲时可删 |
| `scripts/thai_letter_pairs/.cache/` | `manual` | 分清系列 Remotion 打包缓存（约 730 MB），可重建，不再重渲时可删 |
