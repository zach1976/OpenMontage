"""「每天分清两个泰语字母」每集文案。focus＝不同处在字母外框里的位置（0–1）；quiz 的 word 必须是 app 里有录音的词。"""
PAIRS = {
 'do_dek-to_tao': dict(zh=['小孩', '乌龟'], cover=['泰文小孩', '还是乌龟'], title='泰文小孩和乌龟怎么分',
  hook='这两个泰语字母，哪个是小孩，哪个是乌龟？', part='头顶', focus=[.5, .06],
  diff=['小孩的头顶，是圆的。', '乌龟的壳，磕了一个坑。'], tag=['圆的', '有个坑'],
  write=['圆圆地绕过头顶。', '到了头顶，往下凹一下。'],
  word=dict(th='ตา', head='ต', zh='眼睛', of=1),
  bg=['#FFE28C', '#A9E5BC'], stripe=['#FFD768', '#93DBAA'], main=['#D2401F', '#0E6F4C']),
 # hue：两块颜色各取 HUE 里的一种；focus 省略＝自动找差别最大的位置，写了就用 [[A], [B]]（字母外框内 0–1）
 'bo_baimai-po_pla': dict(zh=['叶子', '鱼'], cover=['泰文叶子', '还是鱼'], title='泰文叶子和鱼只差一截', hook='这两个泰语字母，一个是叶子，一个是鱼。', part='右边',
  diff=['叶子的两边，一样高。', '鱼的右边，翘起一条尾巴。'], tag=['一样高', '高一截'], write=['右边往上，和左边一样高。', '右边一直往上，高出一截。'], word=dict(th='ปู', head='ป', zh='螃蟹', of=1), hue='green blue'),
 'pho_phueng-fo_fa': dict(zh=['蜜蜂', '盖子'], cover=['泰文蜜蜂', '还是盖子'], title='泰文蜜蜂和盖子一眼分清', hook='泰文里的蜜蜂和盖子，长得几乎一样。', part='右边',
  diff=['蜜蜂的两边，一样高。', '盖子掀起来了，右边高出一截。'], tag=['一样高', '高一截'], write=['右边往上，和左边一样高。', '右边一直往上，高出一截。'], word=dict(th='ฝน', head='ฝ', zh='雨', of=1), hue='yellow purple'),
 'pho_phan-fo_fan': dict(zh=['高脚盘', '牙齿'], cover=['泰文高脚盘', '还是牙齿'], title='泰文牙齿比高脚盘高一截', hook='哪个是高脚盘，哪个是牙齿？', part='右边',
  diff=['高脚盘的两边，一样高。', '牙齿的右边，高出一截。'], tag=['一样高', '高一截'], write=['右边往上，和左边一样高。', '右边一直往上，高出一截。'], word=dict(th='ฟัง', head='ฟ', zh='听', of=1), hue='orange teal'),
 'pho_phueng-pho_phan': dict(zh=['蜜蜂', '高脚盘'], cover=['泰文蜜蜂', '还是高脚盘'], title='泰文蜜蜂的小圈朝哪边', hook='这两个字母，小圈的方向不一样。', part='小圈',
  diff=['蜜蜂的小圈，朝里面。', '高脚盘的小圈，朝外面。'], tag=['圈朝里', '圈朝外'], write=['小圈朝里，中间提到半腰。', '小圈朝外，中间提到头顶。'], word=dict(th='ผัก', head='ผ', zh='蔬菜', of=0), hue='yellow pink', focus='loop'),
 'cho_chang-so_so': dict(zh=['大象', '链子'], cover=['泰文大象', '还是链子'], title='泰文大象和链子差个坑', hook='泰文里的大象，和链子特别像。', part='头上',
  diff=['大象的头，是平滑的。', '链子的头，凹了一个坑。'], tag=['没有坑', '有个坑'], write=['先画个小圈，再绕过去，头上不凹。', '小圈往上，头上凹一下。'], word=dict(th='ซื้อ', head='ซ', zh='买', of=1), hue='blue orange', focus='b'),
 'no_nu-mo_ma': dict(zh=['老鼠', '马'], cover=['泰文老鼠', '还是马'], title='泰文老鼠和马看脚下', hook='一个是老鼠，一个是马，你分得清吗？', part='脚下',
  diff=['老鼠的第二个圈，在右脚。', '马的第二个圈，在左脚。'], tag=['圈在右脚', '圈在左脚'], write=['写到底，往右走，在右脚绕圈。', '写到底，就在左脚绕圈。'], word=dict(th='มือ', head='ม', zh='手', of=1), hue='purple yellow'),
 'kho_khwai-do_dek': dict(zh=['水牛', '小孩'], cover=['泰文水牛', '还是小孩'], title='泰文水牛和小孩别认反', hook='水牛和小孩，很多人都会认反。', part='小圈',
  diff=['水牛的线，从小圈左边出来。', '小孩的线，从小圈右边出来。'], tag=['左边出来', '右边出来'], write=['从小圈左边出来，滑到左脚。', '从小圈右边出来，滑到左脚。'], word=dict(th='ดี', head='ด', zh='好', of=1), hue='teal orange', focus='loop'),
 'kho_khwai-so_sala': dict(zh=['水牛', '亭子'], cover=['泰文水牛', '还是亭子'], title='泰文亭子比水牛多个角', hook='给水牛加一个小角，它就成了亭子。', part='右上角',
  diff=['水牛的头顶，光光的。', '亭子的右上角，翘着屋檐。'], tag=['没有角', '翘个角'], write=['写到底，就停笔。', '写到底，再补一个小角。'], word=dict(th='คน', head='ค', zh='人', of=0), hue='green pink'),
 'tho_thung-pho_samphao': dict(zh=['袋子', '帆船'], cover=['泰文袋子', '还是帆船'], title='泰文袋子和帆船看左脚', hook='袋子和帆船，差别藏在脚上，你看出来了吗？', part='左脚',
  diff=['袋子的小圈，朝里面。', '帆船的小圈，朝外面。'], tag=['圈朝里', '圈朝外'], write=['左脚小圈朝里，再往上走。', '左脚小圈朝外，再往上走。'], word=dict(th='ภาพ', head='ภ', zh='图片', of=1), hue='orange blue', focus='loop'),
 'lo_ling-so_suea': dict(zh=['猴子', '老虎'], cover=['泰文猴子', '还是老虎'], title='泰文老虎比猴子多条尾巴', hook='猴子添一条尾巴，就变成老虎。', part='右上角',
  diff=['猴子的头顶，没有尾巴。', '老虎的尾巴，翘在右上角。'], tag=['没尾巴', '有尾巴'], write=['绕过头顶，停在左上角。', '写完以后，再甩一条尾巴。'], word=dict(th='สี', head='ส', zh='颜色', of=1), hue='yellow green'),
 'o_ang-ho_nokhuk': dict(zh=['盆', '猫头鹰'], cover=['泰文的盆', '还是猫头鹰'], title='泰文的盆和猫头鹰怎么认', hook='这两个里面，有一个是猫头鹰，是哪个？', part='头顶',
  diff=['这个盆，头顶绕过去就停。', '猫头鹰的头顶，多绕一圈。'], tag=['绕过去', '多一圈'], write=['绕过头顶，停在左上角。', '到了头顶，再绕一圈甩出去。'], word=dict(th='ออก', head='อ', zh='出去', of=0), hue='blue purple'),
 'do_chada-to_patak': dict(zh=['头冠', '刺棒'], cover=['泰文头冠', '还是刺棒'], title='泰文头冠和刺棒看脚下', hook='这两个字母很少见，也最容易看错。', part='脚下',
  diff=['头冠的脚下，直接绕圈。', '刺棒的脚下，多折一道弯。'], tag=['直接绕圈', '多一道弯'], write=['写到底，往左绕一个小圈。', '写到底，先折一道弯，再绕圈。'], word=dict(th='ปรากฏ', head='ฏ', zh='出现', of=1, ask='这个词里面，有谁？'), hue='pink teal'),
 'tho_thahan-ho_hip': dict(zh=['士兵', '箱子'], cover=['泰文士兵', '还是箱子'], title='泰文箱子比士兵多个圈', hook='士兵和箱子，就差一个小圈。', part='右上角',
  diff=['士兵的右上角，没有圈。', '箱子的右上角，绕了一个圈。'], tag=['没有圈', '有个圈'], write=['斜着提上去，直直落下。', '斜着提上去，先绕个圈，再落下。'], word=dict(th='หมู', head='ห', zh='猪', of=1), hue='green yellow'),
 'kho_khai-cho_chang': dict(zh=['蛋', '大象'], cover=['泰文的蛋', '还是大象'], title='泰文的蛋加尾巴变大象', hook='一个是蛋，一个是大象，怎么会长得这么像？', part='右上角',
  diff=['蛋的右边，写完就停。', '大象的右上角，甩着小尾巴。'], tag=['没尾巴', '有尾巴'], write=['右边往上，写完就停笔。', '右边往上，再甩出小尾巴。'], word=dict(th='ข้าว', head='ข', zh='米饭', of=0), hue='orange purple', focus=[.95, .08]),
}
ORDER = list(PAIRS)
HUE = dict(yellow=('#FFE28C', '#FFD768', '#B26A00'), green=('#BFEBB4', '#A9DF9C', '#1F7A34'), blue=('#B5E0FA', '#9BD2F4', '#1762B0'), purple=('#DCD0FA', '#CDBDF4', '#6440B8'),
 orange=('#FFD0AE', '#FFC095', '#C9421A'), teal=('#A9E8DF', '#92DCD1', '#0B7268'), pink=('#FFCBD8', '#FFB8C9', '#BF2C5C'))
for _e in PAIRS.values():
    if 'hue' in _e: _e['bg'], _e['stripe'], _e['main'] = map(list, zip(*[HUE[h] for h in _e['hue'].split()]))
