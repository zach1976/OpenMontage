"""第四轮泰语词卡。四宫格按左上、右上、左下、右下排列。"""

from restyle_prompts import C, G, W


P = {
    "689_cover": C.format(
        "At a Bangkok fruit stall, a grinning woman identifies a mystery durian by smell alone, eyes squeezed shut and finger raised."
    ),
    "689_g1": G.format(  # 知道了、不知道、知道吗、知道（礼貌）
        "A passenger follows the ferryman's pointing finger toward the boarding ramp, then nods brightly in understanding",
        "A man at a crossroads shrugs at a lost cyclist, both palms up and eyebrows knitted",
        "Holding a strange seedpod, a gardener leans toward her neighbor with questioning eyes and points to the pod",
        "A Thai man answers an older visitor with a courteous nod and slight bow, confidently indicating the correct doorway",
    ),
    "689_g2": G.format(  # 认识、感觉、了解、识破
        "Across a crowded pier two old friends recognize each other, faces lighting up as their hands reach out",
        "A woman tests bathwater with her fingertips and wrinkles her nose at the unexpected chill",
        "After a pottery demonstration, an apprentice nods and shows the teacher exactly where the loose wheel pin belongs",
        "At a picnic a sharp-eyed guest lifts the magician's sleeve, revealing the hidden lime behind his empty palm",
    ),
    "689_g3": G.format(  # 想知道、也知道、刚知道、谁知道
        "A curious cook cranes her neck toward a closed steamer as wisps escape beneath its lid",
        "Beside a friend pointing out a hidden bird, a second birdwatcher smiles knowingly and points to the same branch",
        "Seeing tiny green shoots inside his supposedly empty planter for the first time, a tenant gasps in delighted realization",
        "A host holds up a mystery kitchen utensil and scans the whole table for volunteers, eyebrows raised",
    ),
    "684_cover": C.format(
        "At a Thai canal pier, a puzzled boatman lifts a single enormous sunhat overhead while three passengers point at themselves."
    ),
    "684_g1": G.format(  # 我的、你的、他的、谁的
        "In a shared hallway a woman hugs her red umbrella to her chest and taps herself proudly",
        "A porter offers a traveler the missing half of her paired sandals, pointing directly at her",
        "At a beach shelter a woman points from a stray straw hat to its male owner napping nearby",
        "A cafe worker raises a forgotten scarf above the tables, looking from guest to guest with questioning eyes",
    ),
    "684_g2": G.format(  # 吃的、用的、礼物、土特产
        "A hungry passenger opens a banana leaf parcel packed with sticky rice and grilled mushrooms on the ferry",
        "A housekeeper lays a toothbrush, comb and bar of soap beside a basin in a tiled bathroom",
        "On a shaded terrace a smiling man presents his sister with a small box tied with a silk bow",
        "Back from Chiang Mai, a traveler opens her suitcase and hands her host a locally painted mulberry paper parasol",
    ),
    "684_g3": G.format(  # 真货、假货、好多东西、买东西
        "A fruit grower cuts open a genuine mangosteen to reveal glossy white segments inside its thick purple rind",
        "A startled shopper turns over an imitation mango, discovering a hollow plastic underside and molded seam",
        "A tenant barely peeks over an armload of baskets, pillows and cookware in a crowded apartment doorway",
        "A customer drops plain metal coins into a vendor's palm while taking a bag of green limes",
    ),
    "685_cover": C.format(
        "At a Bangkok lunch stall, a laughing cook lifts a domed rice lid and greets her approaching friend with an enormous serving spoon."
    ),
    "685_g1": G.format(  # 吃什么、吃饭、喝水、吃水果
        "At a food counter a diner points between curry and noodles, raising questioning eyebrows toward his companion",
        "A seamstress on her lunch break lifts a spoonful of steamed rice from her plate to her mouth",
        "A thirsty gardener tips a clear glass of water to his lips beside a vegetable bed",
        "On a sunny balcony a woman bites a ripe guava wedge over a bowl of cut tropical fruit",
    ),
    "685_g2": G.format(  # 吃了、不吃、想吃、吃辣
        "A satisfied guest pats his belly and shows the cook his scraped plate when offered another helping",
        "A passenger closes her lips and shakes her head as a companion offers her a snack",
        "Outside a bakery a hungry cyclist stares longingly through the glass at a warm coconut bun",
        "At a riverside table a diner bites into red chili salad, fanning his flushed cheeks with delight",
    ),
    "685_g3": G.format(  # 吃吗、不能吃、好吃、在哪吃
        "A picnic guest extends a peeled banana toward her companion, eyebrows raised as she waits for his answer",
        "At a kitchen sink a cook recoils from a split loaf speckled with unmistakable green mold",
        "On a shaded porch a woman savors a spoonful of curry with closed eyes and an enthusiastic thumbs up",
        "Carrying lunch baskets, a man gestures questioningly between a picnic table under palms and an open dining pavilion",
    ),
    "686_cover": C.format(
        "A smiling Thai grandmother beckons from her teak doorway with both hands as her grown daughter hurries up the garden path."
    ),
    "686_g1": G.format(  # 来自、来这、不来、先来
        "Stepping ashore with his satchel, a traveler points back across the narrow canal to the village he came from",
        "A flower seller beckons a shopper closer and taps the empty spot right beside her stall",
        "A woman inside her apartment shakes her head at friends beckoning from a departing open shuttle",
        "At a pavilion the first guest proudly holds the door for friends still climbing the steps behind him",
    ),
    "686_g2": G.format(  # 来吃、来看、来帮、来工作
        "A host lifts a steaming platter in welcome as a hungry neighbor arrives at the garden table",
        "A visitor comes through the greenhouse door, leaning in eagerly to see the orchid her friend is showing",
        "A passerby hurries up and takes the other handle of a heavy basket from a grateful vendor",
        "A baker arrives through the kitchen doorway at sunrise, slipping on her apron beside the waiting dough",
    ),
    "686_g3": G.format(  # 到了、回来、刚到、来晚了
        "A guest stands at the open garden gate waving to announce his arrival to the waiting host",
        "An older woman opens her own front door with a travel bag, beaming at her dog bounding out to welcome her home",
        "A passenger still has one foot on the ferry ramp as the welcoming boatman takes her bag",
        "A breathless man slips through a workshop door, sheepishly facing classmates whose clay pots are already finished",
    ),
    "688_cover": C.format(
        "From a pink Bangkok taxi, a curious driver follows his passenger's dramatically outstretched finger toward a sunlit golden temple ahead."
    ),
    "688_g1": G.format(  # 去哪、不去、先走、一起去
        "A driver turns toward his passenger and gestures questioningly at a fork where two roads diverge",
        "A woman stays planted on her porch, shaking her head at a friend inviting her onto a bicycle ride",
        "At the trailhead a hiker waves goodbye over her shoulder while the others are still tying their shoes",
        "Two friends link arms and step onto a ferry together, matching canvas bags swinging at their sides",
    ),
    "688_g2": G.format(  # 去吃、去看、去买、去睡
        "A hungry worker follows the smell of grilled chicken toward a street stall, spoon already in hand",
        "A birdwatcher strides toward the marsh lookout with binoculars raised toward a flock of white egrets",
        "A woman heads toward the vegetable seller with an empty shopping basket and an open coin purse",
        "A yawning tenant leaves the sitting room carrying a pillow toward the freshly turned down bed",
    ),
    "688_g3": G.format(  # 走了、回去、等下去、走不动
        "A woman waves from the empty pier at her departing friend's back on a ferry already offshore",
        "Halfway down the lane a shopper turns back toward the basket she left on the shop counter",
        "At the doorway a runner signals one moment to waiting friends while finishing the laces on his shoe",
        "An exhausted hiker sinks onto a shaded bench, rubbing his tired calves as his companions continue uphill",
    ),
    "690_cover": C.format(
        "In a Thai pottery shed, a potter lifts a lid she just made, delighted to find it fits her wobbly teapot perfectly."
    ),
    "690_g1": G.format(  # 做完、做什么、做了、做得到
        "A weaver snips the final strand from a completed basket and holds it up with a satisfied grin",
        "A neighbor peers over a carpenter's shoulder at an unfinished wooden frame, palms open in puzzled curiosity",
        "Asked to water the herbs, a tenant points to the already damp soil and empty watering can",
        "In a courtyard a woman confidently spins a bamboo hoop on her fingertip for her wide-eyed friends",
    ),
    "690_g2": G.format(  # 工作、做饭、决定、做发型
        "At a sunny workbench a cabinetmaker in a cotton shirt carefully planes a long teak board",
        "A home cook tosses basil and vegetables in a wok beside a waiting bowl of rice",
        "At a fork in a paddy path, a walker studies both routes, then decisively plants her foot on the left branch",
        "A hairdresser twists a customer's hair into a neat bun and secures it before a mirror",
    ),
    "690_g3": G.format(  # 怎么做、别做、重做、做错
        "Holding a loose palm strip beside a finished fish ornament, a beginner asks the weaver to demonstrate the fold",
        "A gardener raises a firm stopping palm as her friend tips a full watering can over an already soggy seedling",
        "A potter starts the bowl again with fresh clay beside the collapsed first attempt on her bench",
        "A tailor holds up trousers with one pocket sewn upside down, staring in dismay as his thimble falls out",
    ),
    "691_cover": C.format(
        "In a Thai market, a woman's chin barely clears the pastry counter as she rises on tiptoe, eyes fixed on one golden fritter."
    ),
    "691_g1": G.format(  # 想吃、想去、想睡、想回家
        "A hungry visitor licks his lips as a cook lifts fragrant coconut pancakes from the griddle",
        "Seeing friends board a longtail boat, a woman clutches her sunhat and points eagerly to the last vacant seat",
        "On the evening train a passenger yawns and eyes the folded travel pillow in her lap",
        "In a guesthouse a homesick traveler hugs a photo of his parents on their porch beside his packed bag",
    ),
    "691_g2": G.format(  # 想知道、想见、想学、想说
        "A curious florist leans toward a closed gift basket, one eyebrow raised as she gently lifts the lid",
        "At a pier a woman hugs her sister's portrait and searches the faces of arriving passengers expectantly",
        "Beside a skilled reed weaver an eager visitor offers a bundle of reeds and motions to copy her hands",
        "At a lively supper a quiet guest raises a finger and opens his mouth, waiting for a pause",
    ),
    "691_g3": G.format(  # 不想、想要、想买、想看
        "A sleepy tenant buries her face in a cushion and waves away the running shoes her flatmate offers",
        "At a picnic a woman reaches toward the last jasmine garland with both hands and an imploring smile",
        "A market visitor eagerly opens his coin purse while pointing out the indigo scarf hanging above the seller",
        "Outside a puppet booth a curious woman rises on tiptoe, trying to see the performance over taller spectators",
    ),
    "692_cover": C.format(
        "At a Thai floating market, a grinning vendor pops her head above a mound of green coconuts and waves to a searching customer."
    ),
    "692_g1": G.format(  # 在哪、在家、在这里、在那里
        "At a busy pier a traveler shows a friend's photograph to the boatman and scans the crowd questioningly",
        "A woman settles into her own living room, slippers on, feet tucked beside her cat on the sofa",
        "Beside the cafe entrance a man taps his chest and waves high to catch his searching friend's eye",
        "From a footbridge a cyclist points across the canal toward her companion clearly visible on the far bank",
    ),
    "692_g2": G.format(  # 不在、正在吃、正在做、正在说
        "A visitor peers into an empty pottery studio while a neighbor gestures that the absent potter has gone out",
        "At a roadside table a diner pauses with noodles halfway into her mouth, cheeks already full",
        "A basketmaker's fingers thread a strip into the unfinished side of a basket, loose ends fanning outward",
        "In a shady courtyard a man speaks mid-sentence with animated hands while his seated companions listen",
    ),
    "692_g3": G.format(  # 过得好、在一起、还在、住很久
        "On her bright veranda a healthy retiree smiles over breakfast, fresh fruit and thriving herbs within reach",
        "Two partners squeeze onto the same riverside bench, shoulders touching as they share a bowl of rambutans",
        "After the other stalls close, one seller still sits beside her glowing lamp and waves to a returning shopper",
        "At his weathered doorway an older resident holds a faded picture of his adult younger self planting the now towering frangipani",
    ),
    "989_cover": C.format(
        "A Thai key cutter holds a matching key beside a lock at eye level, eyebrows soaring as the delighted customer gives two thumbs up."
    ),
    "989_g1": G.format(  # 是的、不是、对吗、没错
        "Asked if the nearby basket is his, a man nods politely with one hand on his chest",
        "A guest shakes her head at the offered jacket, pointing to her own coat on a chair",
        "A novice holds a folded lotus leaf beside the teacher's example and tilts his head for confirmation",
        "A carpenter beams and gives an emphatic thumbs up as her apprentice fits the exact piece into place",
    ),
    "989_g2": G.format(  # 一定是、应该是、可能是、也是
        "A beachcomber confidently points from a distinctive ridged sandal sole to its perfect imprint in the wet sand",
        "Comparing a pale blue thread to a faded hem, a tailor gives a tentative nod at the close match",
        "At a luggage rack a traveler hovers between two similar baskets, indicating one with a doubtful half shrug",
        "When one birdwatcher points out a kingfisher, her companion lowers his binoculars and nods in agreement",
    ),
    "989_g3": G.format(  # 对了、是不是、是那样、不是那样
        "A tile setter rotates a misplaced tile until the floral pattern finally matches, then snaps her fingers in recognition",
        "A ferryman holds up a lost hat and points questioningly at a passenger, awaiting a nod or headshake",
        "A weaving teacher nods at her pupil's hand position and mirrors it exactly with her own reed strips",
        "A dance instructor shakes his head at crossed wrists and gently demonstrates the intended open hand position",
    ),
    "990_cover": C.format(
        "At a Thai fruit stall, a vendor parts apparently empty banana leaves at eye level, grinning as a heap of rambutans tumbles into view."
    ),
    "990_g1": G.format(  # 有吗、没有、还有、有些
        "Holding an empty egg tray at a farm stall, a shopper peers questioningly into the vendor's covered basket",
        "An apartment dweller tips a clear rice jar upside down over his open palm and shrugs",
        "After the serving tray empties, a smiling cook lifts another lid to reveal more dumplings underneath",
        "Asked for seeds, a gardener opens her palm to show a modest scattering from her little pouch",
    ),
    "990_g2": G.format(  # 有人、有东西、有钱、有时间
        "A visitor cups her eyes at a workshop window and spots someone inside waving back through the glass",
        "At a pier a boatman opens a storage hatch and discovers a wrapped parcel tucked inside",
        "At a fruit cart a customer opens a pouch brimming with plain metal coins and smiles confidently",
        "With all the baskets packed, a florist hangs up her apron and pulls up a chair for a leisurely chat",
    ),
    "990_g3": G.format(  # 有多、有少、有什么、有问题
        "A grower grins from behind a mountain of pomelos spilling out of several baskets at harvest",
        "A baker tilts a broad mixing bowl to gather the last tiny pinch of flour in one corner",
        "At a picnic a guest lifts the hamper lid questioningly as her host shows the fruit, cups and rice parcels inside",
        "A cyclist crouches beside a clearly flattened tire, frowning at the sagging rubber against the pavement",
    ),
    "503_cover": C.format(
        "At a Thai market, a vendor rewards a helper with a mango while a sneaky shopper pulls the bottom orange and topples the stack into his lap."
    ),
    "503_g1": G.format(  # 做、好、得到、坏
        "In a palm grove a craftsman twists fresh leaves into a fish ornament, one fin still taking shape",
        "At a rainy bus stop a woman tilts her umbrella over a stranger carrying groceries",
        "At the finish of a village race, a delighted runner receives a jasmine garland from the organizer's hands",
        "A sneaky guest slips someone else's bracelet into her pocket while its owner looks away at the picnic",
    ),
    "505_cover": C.format(
        "On a Thai farm, a startled ox peers back as its cart rounds a tight bend, the enormous spoked wheel throwing a perfect circular shadow."
    ),
    "505_g1": G.format(  # 轮圈、牛车、车辐、因果循环
        "Against a pale workshop wall a wheelwright holds up the bare circular wooden rim before fitting any spokes",
        "A broad horned ox in a wooden yoke pulls a traditional two wheeled timber cart along a paddy lane",
        "At a barn door a carpenter slots a pale wooden spoke between the central hub and outer rim",
        "Seen from above, a farm cart returns to its own starting tracks after circling a lone tamarind tree",
    ),
    "591_cover": C.format(
        "High in the frame on a Thai canal terrace, a woman smiles at one ripe mango in her palms above a quiet expanse of pale water."
    ),
    "591_s1": C.format(
        "A single jasmine flower in a chipped earthen cup catches dawn light on a high Thai windowsill above a broad plain limewashed wall."
    ),
    "591_s2": C.format(
        "On the far bank of a Thai rice pond, two farmers happily share one banana leaf lunch above a still field of reflected sky."
    ),
    "622_cover": C.format(
        "On a Thai island pier, a traveler lowers her binoculars and smiles at a kingfisher beside her, high above a clear band of turquoise sea."
    ),
    "622_s1": C.format(
        "At a northern Thai overlook, a walker turns from the distant summit to smell a ginger lily beside her face above smooth sunlit mist."
    ),
    "622_s2": C.format(
        "At a Thai garden gate a cyclist pauses to enjoy sunlight warming his face, flowering branches overhead and an uninterrupted cream wall across the middle."
    ),
    "637_cover": C.format(
        "On a Chiang Mai pottery shelf, a potter proudly holds today's straight bowl beside her own lopsided first bowl, above a plain sunlit plaster wall."
    ),
    "637_s1": C.format(
        "High on a Thai gardener's veranda, she holds yesterday's life-size sprout photo beside the same taller seedling, with soft green paddies across the middle."
    ),
    "637_s2": C.format(
        "On a Thai weaver's high bamboo rail, her even new reed basket rests beside her crooked practice basket above a wide band of morning mist."
    ),
    "588_cover": C.format(
        "On a Thai dyer's high drying line, white cotton touching red cloth blushes pink while another corner touching indigo turns blue above pale plaster."
    ),
    "588_s1": C.format(
        "Above a broad sunlit Thai garden wall, a woman idly mimics her grumbling neighbor's scowl as they lean on the parapet together."
    ),
    "588_s2": C.format(
        "At sunrise on a distant Thai lakeshore, a newcomer mirrors the relaxed stretches of neighbors beside her, their silhouettes high above still luminous water."
    ),
    "117_cover": C.format(
        "A joyful Thai woman in a flower shirt gives two enormous thumbs up while friends splash water behind her at a sunny Songkran street party."
    ),
    "583_cover": C.format(
        "In a Thai courtyard, a huge elephant perks its ears beside a giant clock with plain brass hands pointing straight up and sideways on an unmarked dial."
    ),
    "584_cover": C.format(
        "In a Thai courtyard, a curious rooster tilts its red comb toward a matching flame inside a closed glass lantern on a high ledge."
    ),
}


def main():
    W.mkdir(parents=True, exist_ok=True)
    constraints = (
        " Anyone shown wears everyday clothing. No celebrities, banknotes, violence, drunkenness or revealing outfits."
    )
    for name, prompt in P.items():
        (W / f"{name}.txt").write_text(prompt + constraints + "\n", encoding="utf-8")
    print(" ".join(P))


if __name__ == "__main__":
    main()
