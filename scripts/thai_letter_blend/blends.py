"""「每天用字母拼一个音」每集数据。pos＝元音挂在哪：below/above/right/left。say 每行：场景, 语言(zh/th), 文字, 后面留白, 标记（画面靠标记找时间点）。
pics：每个词的图——art:字母id（现成插画）或 draw:名字（Blend.tsx 里自绘）。"""
BLENDS = {
 'pu': dict(cons='po_pla', vowel='sara_uu', pos='below', word='ปู', zh='螃蟹', cover=['泰文字母', '拼出螃蟹'], title='泰文字母拼出一只螃蟹',
  say=[('hook', 'zh', '两块字母拼一拼，就能读出螃蟹。', .35, 'hook'),
   ('a', 'zh', '第一块，是鱼。它念', .12, 'a'), ('a', 'th', 'ปอ', .45, 'a1'),
   ('b', 'zh', '第二块，是元音。它念', .12, 'b'), ('b', 'th', 'อู', .3, 'b1'), ('b', 'zh', '嘴巴收圆，声音拉长。', .45, 'b2'),
   ('join', 'zh', '这个元音，要挂在字母脚下。', .4, 'join'),
   ('blend', 'zh', '拼起来。', .2, 'go'), ('blend', 'th', 'ปอ', .45, 'r1a'), ('blend', 'th', 'อู', .5, 'r1b'), ('blend', 'th', 'ปอ', .08, 'r2a'), ('blend', 'th', 'อู', .4, 'r2b'), ('blend', 'th', 'ปู', .35, 'r3'),
   ('mean', 'zh', '就是螃蟹。', .3, 'mean'), ('mean', 'zh', '跟我读。', .15, 'me2'), ('mean', 'th', 'ปู', 1.5, 'f1'), ('mean', 'th', 'ปู', .5, 'f2'),
   ('swap', 'zh', '把鱼换成蛇，再拼一次。', .2, 's1'), ('swap', 'th', 'งู', .2, 's1w'), ('swap', 'zh', '还真是一条蛇。', .45, 's1z'),
   ('swap', 'zh', '换成小孩，你来读。', 1.6, 's2'), ('swap', 'th', 'ดู', .2, 's2w'), ('swap', 'zh', '意思是看。', .5, 's2z'),
   ('app', 'zh', '元音也能动手写，写完马上打分。', 1.5, 'app'), ('outro', 'zh', '学习泰语，从学泰语字母开始。', 1.6, 'outro')],
  swaps=[dict(cons='ngo_ngu', word='งู', zh='蛇', pic='art:ngo_ngu', name='换成蛇'), dict(cons='do_dek', word='ดู', zh='看', pic='draw:eyes', name='换成小孩')],
  pic='draw:crab', name='鱼', where='挂在脚下', pal=dict(bg='#E3F4FF', bg2='#FFF3D6', a='#F2683C', a2='#C9441C', v='#2F8FE0', v2='#1C68AE', ink='#17324A', main='#D94A1E', second='#1C68AE', pale='#D6E6F0', table='#F3C98B', table2='#DDAA62')),
}

# 元音的积木：[(位置, 用 strokes.json 里的第几笔)]；没列的＝一整块
PARTS = {
 'sara_uu': [('below', None)], 'sara_u': [('below', None)], 'sara_i': [('above', None)], 'sara_ii': [('above', None)], 'sara_ue_short': [('above', None)],
 'sara_aa': [('right', None)], 'sara_a': [('right', None)], 'sara_or': [('right', None)], 'sara_e_long': [('left', None)], 'sara_ae_long': [('left', None)], 'sara_oo': [('left', None)],
 'sara_ai_maimalai': [('left', None)], 'sara_ai_maimuan': [('left', None)], 'sara_ue_long': [('above', [0, 1]), ('right', [2])], 'sara_or_short': [('left', [0]), ('right', [1, 2, 3])],
 'sara_oe_long': [('left', [0]), ('right', [1])], 'sara_oe_short': [('left', [0]), ('right', [1, 2, 3])], 'sara_ia': [('left', [0]), ('above', [1]), ('right', [2])], 'sara_uea': [('left', [0]), ('above', [1, 2]), ('right', [3])],
 'sara_ua': [('above', [0]), ('right', [1])], 'sara_am': [('above', [0]), ('right', [1])], 'sara_ao': [('left', [0]), ('right', [1])], 'sara_e_short': [('left', [0]), ('right', [1, 2])],
 'sara_ae_short': [('left', [0, 1]), ('right', [2, 3])], 'sara_o_short': [('left', [0]), ('right', [1, 2])]}
CN = dict(ko_kai='鸡', kho_khai='蛋', kho_khwai='水牛', cho_chan='盘子', to_tao='乌龟', tho_thung='袋子', tho_thong='旗子', po_pla='鱼', pho_phan='高脚盘', fo_fan='牙齿', o_ang='盆', mo_ma='马', so_suea='老虎', do_dek='小孩',
 bo_baimai='叶子', yo_yak='夜叉', ro_ruea='船', lo_ling='猴子', ho_hip='箱子', wo_waen='戒指', no_nu='老鼠', pho_phueng='蜜蜂', ngo_ngu='蛇', kho_rakhang='钟')
LEFT = '它写在字母左边，读的时候却在后面。'
MOUTH = dict(open='嘴巴张大，', o='嘴巴收圆，', smile='嘴角往两边拉，', half='嘴巴半开，', flat='牙齿轻轻合上，')
L, X = '声音拉长。', '声音要短。'
# id: 辅音, 元音, 嘴型, 长/短, 放哪里（旁白, 屏上）, 词, 意思, 图, 封面第二行, 标题, 开头, 换字母[(辅音, 词, 意思, 图)…], 收尾块(字母id 或 tone:符号)
N = {
 'ta': ('to_tao', 'sara_aa', 'open', L, '这个元音，站在字母右边。', '站在右边', 'ตา', '眼睛', 'draw:eyes', '拼出眼睛', '泰文字母拼出一双眼睛', '两块字母，拼出一双眼睛。', [('kho_khai', 'ขา', '腿', 'leg-light'), ('yo_yak', 'ยา', '药', 'pill')], None),
 'pi': ('po_pla', 'sara_ii', 'smile', L, '这个元音，戴在字母头顶。', '戴在头顶', 'ปี', '年', 'tear-off-calendar', '拼出一年', '给泰文的鱼戴顶帽子', '给鱼戴一顶帽子，它就变成了年。', [('do_dek', 'ดี', '好', 'thumbs-up-light'), ('so_suea', 'สี', '颜色', 'artist-palette')], None),
 'mue': ('mo_ma', 'sara_ue_long', 'flat', L, '它分成两块，一块在头顶，一块在右边。', '头顶和右边', 'มือ', '手', 'waving-hand-light', '拼出一只手', '泰文里的手是怎么拼的', '伸出你的手，泰文的手这样拼。', [('tho_thung', 'ถือ', '拿', 'shopping-bags')], None),
 'kaeng': ('ko_kai', 'sara_ae_long', 'open', L, LEFT, '写在左边', 'แกง', '咖喱', 'curry-rice', '拼出咖喱', '泰文菜单上的咖喱怎么拼', '在泰国点咖喱，先认这几块字母。', [('pho_phan', 'แพง', '贵', 'money-with-wings'), ('do_dek', 'แดง', '红色', 'red-circle')], 'ngo_ngu'),
 'ko': ('kho_khwai', 'sara_or', 'o', L, '这个元音，站在字母右边。', '站在右边', 'คอ', '脖子', 'giraffe', '拼出脖子', '泰文的脖子只要两块', '说到脖子，你会想到谁？', [('kho_khai', 'ขอ', '请求', 'folded-hands-light'), ('ro_ruea', 'รอ', '等', 'hourglass-not-done')], None),
 'fai': ('fo_fan', 'sara_ai_maimalai', 'open', X, LEFT, '写在左边', 'ไฟ', '火', 'fire', '拼出一团火', '泰文字母拼出一团火', '两块字母碰一碰，着火了。', [('po_pla', 'ไป', '去', 'airplane')], None),
 'chai': ('cho_chan', 'sara_ai_maimuan', 'open', X, LEFT, '写在左边', 'ใจ', '心', 'red-heart', '拼出一颗心', '泰文的心原来这样拼', '心这个字，泰文只要两块积木。', [('no_nu', 'ใน', '里面', 'package')], None),
 'to': ('to_tao', 'sara_oo', 'o', L, LEFT, '写在左边', 'โต', '长大', 'seedling', '拼出长大', '泰文的长大只要两块', '小苗长大了，泰文怎么说？', [('o_ang', 'โอ', '哦', 'face-with-open-mouth')], None),
 'kin': ('ko_kai', 'sara_i', 'smile', X, '这个元音，戴在字母头顶。', '戴在头顶', 'กิน', '吃', 'fork-and-knife-with-plate', '拼出一个吃', '泰文的吃三块就拼好', '到泰国，先学会说吃。', [('bo_baimai', 'บิน', '飞', 'bird'), ('do_dek', 'ดิน', '土', 'potted-plant')], 'no_nu'),
 'ko_island': ('ko_kai', 'sara_or_short', 'o', X, '它分成两半，把字母夹在中间。', '两边夹住', 'เกาะ', '岛', 'desert-island', '拼出海岛', '泰国海岛的岛怎么拼', '去泰国跳岛，先认识这个岛字。', [('kho_khwai', 'เคาะ', '敲', 'door'), ('bo_baimai', 'เบาะ', '垫子', 'couch-and-lamp')], None),
 'sua': ('so_suea', 'sara_uea', 'flat', L, '它分成三块，把字母围在中间。', '三面围住', 'เสือ', '老虎', 'art:so_suea', '拼出老虎', '泰文老虎要拼四块', '老虎的名字，要用四块来拼。', [('ro_ruea', 'เรือ', '船', 'art:ro_ruea')], None),
 'tua': ('to_tao', 'sara_ua', 'o', L, '它分成两块，一块在头顶，一块在右边。', '头顶和右边', 'ตัว', '身体', 'person-standing-light', '拼出身体', '泰文的身体和头和牛', '身体，头，还有牛，拼法是一样的。', [('ho_hip', 'หัว', '头', 'person-light'), ('wo_waen', 'วัว', '牛', 'cow')], None),
 'kham': ('kho_khwai', 'sara_am', 'half', X, '它分成两块，头顶一个小圈，右边一根弯钩。', '头顶和右边', 'คำ', '词', 'speech-balloon', '拼出一个词', '泰文里的词怎么拼', '词这个字，泰文自己是怎么拼的？', [('do_dek', 'ดำ', '黑色', 'black-cat'), ('kho_khai', 'ขำ', '好笑', 'rolling-on-the-floor-laughing')], None),
 'choe': ('cho_chan', 'sara_oe_long', 'half', L, '它分成两半，把字母夹在中间。', '两边夹住', 'เจอ', '遇见', 'waving-hand-light', '拼出遇见', '泰文的遇见怎么拼', '遇见一个人，泰文怎么说？', [('tho_thong', 'เธอ', '她', 'woman-light')], None),
 'sia': ('so_suea', 'sara_ia', 'smile', L, '它分成三块，把字母围在中间。', '三面围住', 'เสีย', '坏了', 'low-battery', '拼出坏了', '泰文的坏了怎么拼', '东西坏了，在泰国要会说这个词。', [('mo_ma', 'เมีย', '老婆', 'woman-with-veil-light')], None),
 'bao': ('bo_baimai', 'sara_ao', 'open', X, '它分成两半，把字母夹在中间。', '两边夹住', 'เบา', '轻', 'feather', '拼出一个轻', '泰文的轻像片羽毛', '轻得像羽毛，泰文怎么拼？', [('ro_ruea', 'เรา', '我们', 'we'), ('pho_phueng', 'เผา', '烧', 'fire')], None),
 'phae': ('pho_phan', 'sara_ae_short', 'open', X, '它分成两半，把字母夹在中间。', '两边夹住', 'แพะ', '山羊', 'goat', '拼出山羊', '泰文的山羊和绵羊', '山羊和绵羊，泰文只差一块字母。', [('ko_kai', 'แกะ', '绵羊', 'ewe'), ('to_tao', 'แตะ', '碰一下', 'backhand-index-pointing-right-light')], None),
 'tang': ('tho_thung', 'sara_u', 'o', X, '这个元音，挂在字母脚下。', '挂在脚下', 'ถุง', '袋子', 'art:tho_thung', '拼出袋子', '泰文的袋子变成蚊子', '袋子换一块字母，会飞出一只蚊子。', [('yo_yak', 'ยุง', '蚊子', 'mosquito')], 'ngo_ngu'),
 'thueng': ('tho_thung', 'sara_ue_short', 'flat', X, '这个元音，戴在字母头顶。', '戴在头顶', 'ถึง', '到', 'round-pushpin', '拼出到了', '泰文的到了怎么拼', '坐车到站了，泰文怎么说？', [('do_dek', 'ดึง', '拉', 'magnet')], 'ngo_ngu'),
 'kem': ('ko_kai', 'sara_e_long', 'smile', L, LEFT, '写在左边', 'เกม', '游戏', 'video-game', '拼出游戏', '泰文的游戏一听就懂', '这个词，你一听就懂。', [('mo_ma', 'เมฆ', '云', 'cloud', 'kho_rakhang'), ('lo_ling', 'เลข', '数字', 'input-numbers', 'kho_khai')], 'mo_ma'),
 'pa': ('po_pla', 'sara_a', 'open', X, '这个元音，站在字母右边。', '站在右边', 'ปะ', '补', 'adhesive-bandage', '拼出补一补', '泰文的补像贴创可贴', '破了个口子，泰文教你补一补。', [('cho_chan', 'จะ', '将要', 'soon-arrow'), ('kho_khwai', 'คะ', '礼貌词', 'folded-hands-light')], None),
 'te': ('to_tao', 'sara_e_short', 'smile', X, '它分成两半，把字母夹在中间。', '两边夹住', 'เตะ', '踢', 'soccer-ball', '拼出踢一脚', '泰文的踢球怎么拼', '踢球的踢，泰文念起来也很干脆。', [], None),
 'toh': ('to_tao', 'sara_o_short', 'o', X, '它分成两半，把字母夹在中间。', '两边夹住', 'โต๊ะ', '桌子', 'draw:table', '拼出桌子', '泰文的桌子要戴声调', '餐厅里的桌子，泰文怎么拼？', [('po_pla', 'โป๊ะ', '灯罩', 'draw:lamp')], 'tone:๊'),
 'choeh': ('cho_chan', 'sara_oe_short', 'half', X, '它分成两半，把字母夹在中间。', '两边夹住', 'เจอะ', '碰见', 'oncoming-fist-light', '拼出碰见', '泰文的碰见要读得短', '碰见熟人，泰文有个很短的说法。', [('lo_ling', 'เลอะ', '脏', 'wastebasket')], None),
}
HUE = dict(red=('#F2683C', '#C9441C'), blue=('#2F8FE0', '#1C68AE'), green=('#4DB36A', '#2A7F45'), purple=('#8E6BE0', '#6243AE'), pink=('#EC5F8C', '#B93663'), teal=('#1FA99C', '#127468'), gold=('#EFA51E', '#B06F00'))
SKY = [('#E3F4FF', '#FFF3D6'), ('#FFF0E3', '#FFF9DA'), ('#E9F8E4', '#FFF6D9'), ('#F1ECFF', '#FFF1E6'), ('#FFEAF0', '#FFF6DE')]
WOOD = [('#F3C98B', '#DDAA62'), ('#E9B98A', '#CF9860'), ('#D9C7A2', '#BFA97C')]
CB = [('red', 'blue', 'green'), ('teal', 'pink', 'gold'), ('purple', 'gold', 'teal'), ('blue', 'red', 'purple'), ('pink', 'teal', 'blue'), ('green', 'purple', 'red'), ('gold', 'blue', 'pink')]
for _n, (_k, _v) in enumerate(N.items(), 1):
    c, vw, mo, ln, wz, ws, w, z, pc, cv, ti, hk, sws, fin = _v; ic = lambda p: p if ':' in p else 'icon:'+p; ca, cvw, cf = CB[_n % 7]
    say = [('hook', 'zh', hk, .35, 'hook'), ('a', 'zh', f'第一块，是{CN[c]}。它念', .12, 'a'), ('a', 'th', 'C', .45, 'a1'), ('b', 'zh', '第二块，是元音。它念', .12, 'b'), ('b', 'th', 'V', .3, 'b1'), ('b', 'zh', MOUTH[mo]+ln, .45, 'b2'), ('join', 'zh', wz, .4, 'join'),
     ('blend', 'zh', ['拼起来。', '慢慢靠近。', '先慢，再快。'][_n % 3], .2, 'go'), ('blend', 'th', 'C', .45, 'r1a'), ('blend', 'th', 'V', .5, 'r1b'), ('blend', 'th', 'C', .08, 'r2a'), ('blend', 'th', 'V', .4, 'r2b')]
    if fin: say.append(('blend', 'zh', '头上再加一个声调符号。' if fin.startswith('tone') else f'最后，用{CN[fin]}收尾。', .3, 'fin'))
    say += [('blend', 'th', w, .35, 'r3'), ('mean', 'zh', f'意思是{z}。', .3, 'mean'), ('mean', 'zh', '跟我读。', .15, 'me2'), ('mean', 'th', w, 1.5, 'f1'), ('mean', 'th', w, .5, 'f2')]
    for q, x in enumerate(sws):
        k = 's2' if q == len(sws)-1 else 's1'; both = len(x) > 4
        say += [('swap', 'zh', (f'前后都换掉，你来读。' if k == 's2' else '把前后两块都换掉。') if both else f'换成{CN[x[0]]}，你来读。' if k == 's2' else f'把{CN[c]}换成{CN[x[0]]}，再拼一次。', 1.6 if k == 's2' else .2, k), ('swap', 'th', x[1], .2, k+'w'), ('swap', 'zh', f'意思是{x[2]}。', .5, k+'z')]
    say += [('app', 'zh', ['元音也能动手写，写完马上打分。', '拿手指写一遍元音，看看能得几分。', '元音怎么写，在手机上描一遍就知道。'][_n % 3], 1.5, 'app'), ('outro', 'zh', '学习泰语，从学泰语字母开始。', 1.6, 'outro')]
    bg = SKY[_n % 5]; wd = WOOD[_n % 3]
    BLENDS[_k] = dict(cons=c, vowel=vw, word=w, zh=z, cover=['泰文字母', cv], title=ti, say=say, mouth=mo, name=CN[c], where=ws, pic=ic(pc), final=fin,
      swaps=[dict(cons=x[0], word=x[1], zh=x[2], pic=ic(x[3]), name='前后都换' if len(x) > 4 else '换成'+CN[x[0]], final=x[4] if len(x) > 4 else fin) for x in sws],
      pal=dict(bg=bg[0], bg2=bg[1], a=HUE[ca][0], a2=HUE[ca][1], v=HUE[cvw][0], v2=HUE[cvw][1], f=HUE[cf][0], f2=HUE[cf][1], ink='#17324A', main=HUE[ca][1], second=HUE[cvw][1], pale='#D6E6F0', table=wd[0], table2=wd[1]))
BLENDS['pu'].update(mouth='o', final=None); BLENDS['pu']['pal'].update(f='#4DB36A', f2='#2A7F45')
ORDER = list(BLENDS)
