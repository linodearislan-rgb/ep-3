# Menampilkan daftar suara ElevenLabs di akun Anda (termasuk tautan untuk mendengarkan contohnya).
import json, os, urllib.request, urllib.error
KEY = os.environ.get('ELEVEN_API_KEY', '').strip()
if not KEY:
    raise SystemExit('ELEVEN_API_KEY belum diisi di Settings > Secrets and variables > Actions.')
def get(path):
    req = urllib.request.Request('https://api.elevenlabs.io' + path, headers={'xi-api-key': KEY})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())
os.makedirs('out', exist_ok=True)
lines = ['=== SUARA DI AKUN ANDA (bisa dipakai lewat API) ===', '']
for v in get('/v1/voices').get('voices', []):
    l = v.get('labels') or {}
    lines += [f"{v['name']}  |  ID: {v['voice_id']}", f"  {l.get('gender','?')}, {l.get('age','?')}, {l.get('accent','?')}, {l.get('descriptive') or l.get('use_case') or ''}", f"  Dengar: {v.get('preview_url','-')}", '']
lines += ['', '=== PERPUSTAKAAN SUARA BAHASA INDONESIA (butuh paket berbayar untuk dipakai lewat API) ===', '']
try:
    for v in get('/v1/shared-voices?language=id&page_size=40').get('voices', []):
        lines += [f"{v.get('name')}  |  ID: {v.get('voice_id')}  |  pemilik: {v.get('public_owner_id')}", f"  {v.get('gender','?')}, {v.get('age','?')}, {v.get('accent','?')}: {(v.get('description') or '')[:90]}", f"  Dengar: {v.get('preview_url','-')}", '']
except Exception as e:
    lines.append(f'(perpustakaan tidak bisa dibaca: {e})')
open('out/suara-elevenlabs.txt', 'w', encoding='utf-8').write('\n'.join(lines))
print('\n'.join(lines))
