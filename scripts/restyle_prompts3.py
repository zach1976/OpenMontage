"""第三轮四条样片的出图提示词：高频词 681、禅意 592、谚语 502、元音 582。"""
from restyle_prompts import C, G, W
P = {'681_cover': C.format('a young Thai woman holds a magnifying glass in front of one eye and looks straight at the camera, her eye funny and huge.'),
'681_g1': G.format('two friends at a night market look curiously at something', 'a couple watches a film in a cinema with popcorn', 'a family of adults watches television on a sofa, the screen shows only colours', 'a woman in a clothes shop tries on a hat in front of a mirror'),
'681_g2': G.format('a man leans in very close to inspect a small object with great care', 'a woman points excitedly at something off camera while her friend turns to look', 'a man yawns in front of a television he has clearly watched before', 'a woman turns her head away and covers her eyes with one hand'),
'681_g3': G.format('a well dressed young man looks very good and adjusts his collar', 'an audience of adults smiles, fascinated by a stage show', 'two adult sisters who look very alike side by side', 'a woman relaxes with a face mask and fruit, taking good care of herself'),
'592_cover': C.format('first golden light of a wide sunrise over soft green Thai mountains with a sea of white mist, one small person stands on a wooden deck and breathes in with open arms. Very bright and hopeful.'),
'592_s1': C.format('close view of fresh green leaves with morning dew and warm sunlight behind, soft and very bright.'),
'592_s2': C.format('a quiet bright beach in Thailand just after sunrise, gentle waves, pastel sky, a line of fresh footprints.'),
'502_cover': C.format('a funny Thai cook pours a whole stone mortar of red chilli paste from a small wooden boat into a huge wide river and looks stunned as it vanishes.'),
'502_g1': G.format('a woman pounds chillies in a stone mortar', 'a small bowl of red Thai chilli paste with fresh vegetables', 'red colour dissolving and fading in clear water', 'a very wide calm river in Thailand with green banks'),
'582_cover': C.format('a cheerful cute piglet and a red crab face each other on a bright green Thai farm path, playful, like a children book photo, no people.'),
'582_g1': G.format('a young woman looks through binoculars', 'a cute pink piglet', 'a red crab on a sandy beach', 'a harmless small green snake on a branch')}
for n, t in P.items(): (W / f'{n}.txt').write_text(t + '\n')
print(' '.join(P))
