"""更新待发库存的标题/文案/封面/成片（只动给出的，其余从库里取最新值原样带回；只碰 stage=ready）。
    python3 scripts/vp_update.py <changes.json>     {"<id>": {"title":…, "copy":…, "video":"路径", "cover":"路径", "ai":true}}"""
import json, re, shutil, sys, time
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).parent))
from pull_vp_fields import fetch
from push_to_videopublisher import load_env, _mark_ai
R = Path(__file__).resolve().parent.parent; ch = json.load(open(sys.argv[1])); E = load_env()
VS = {str(v['id']): v for v in json.load(open('/private/tmp/claude-501/s/511229673480/scratchpad/videos.json'))}
slug = {i: VS[i]['normalized_title'] for i in ch}; db = fetch(list(slug.values()))
json.dump({i: db.get(slug[i]) for i in ch}, open(R / f'projects/_review/opt1224/db_backup_{time.strftime("%m%d_%H%M%S")}.json', 'w'), ensure_ascii=False, indent=1)
for i, c in ch.items():
    r, v = db.get(slug[i]), VS[i]
    if not r or r['stage'] != 'ready': print(i, '跳过，库里状态', r and r['stage']); continue
    if r['title'] != v['title'] and r['title'] != c.get('title'): print(i, '跳过：库里标题被改过', r['title']); continue
    t = c.get('title', r['title']); copy = c.get('copy', r['publish_copy']); tags = ' '.join(x for x in re.findall(r'#[^\s#]+', copy) if not re.search(r'[\u0E00-\u0E7F]', x))
    d = {'series_id': str(v['series_id']), 'normalized_title': slug[i], 'title': t, 'sub_series': v['sub_series'], 'publish_copy': copy, 'wechat_copy': f'{t} {tags}'.strip() if ('title' in c or 'copy' in c) else r['wechat_copy'], 'idea_notes': r['idea_notes'] or '', 'file_path': v['file_path'], 'stage': 'ready'}
    if c.get('video'):
        bak = R / f'projects/_review/opt1224/library_old_{i}.mp4'
        if not bak.exists(): shutil.copy2(v['file_path'], bak)
        shutil.copy2(c['video'], v['file_path'])
    f = {'cover': (f'{slug[i]}.jpg', open(c['cover'], 'rb'), 'image/jpeg')} if c.get('cover') else None
    q = requests.post(E['VIDEOPUBLISHER_URL'] + '/api/videos/upsert', data=d, files=f, headers={'Authorization': 'Bearer ' + E['VIDEOPUBLISHER_TOKEN'], 'Accept': 'application/json'}, timeout=120); j = q.json() if q.ok else {}
    ok = j.get('ok') and str(j.get('video_id')) == i
    print(i, t, '✓' if ok else f'✗ {q.status_code} {q.text[:200]}', 'cover' if j.get('cover_url') else '无封面', _mark_ai(int(i), {'series_id': v['series_id']}) if c.get('ai') and ok else '', flush=True)
    if not ok: sys.exit('停下')
a = fetch(list(slug.values()))
bad = [i for i, c in ch.items() if a[slug[i]]['stage'] != 'ready' or a[slug[i]]['title'] != c.get('title', a[slug[i]]['title']) or a[slug[i]]['publish_copy'].strip() != c.get('copy', a[slug[i]]['publish_copy']).strip() or (a[slug[i]]['idea_notes'] or '') != (db[slug[i]]['idea_notes'] or '')]
print('回读核对', len(ch), '条，不一致', bad)
