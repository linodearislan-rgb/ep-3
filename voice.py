# Modul suara bersama untuk semua episode.
# Urutan: 1) ElevenLabs bila ada ELEVEN_API_KEY dan voices.json, 2) suara Microsoft (edge-tts) sebagai cadangan.
import asyncio, json, os, urllib.error, urllib.request

ELEVEN_KEY = os.environ.get('ELEVEN_API_KEY', '').strip()
ELEVEN_MODEL = os.environ.get('ELEVEN_MODEL', 'eleven_multilingual_v2')
ELEVEN_BASE = os.environ.get('ELEVEN_BASE', 'https://api.elevenlabs.io')
VOICE_SET = os.environ.get('VOICE_SET', 'id')   # 'id' = Ardi/Gadis, 'multi' = suara multibahasa

AND, AVA, BRI, EMM = ('en-US-AndrewMultilingualNeural', 'en-US-AvaMultilingualNeural',
                      'en-US-BrianMultilingualNeural', 'en-US-EmmaMultilingualNeural')
REM, VIV = 'fr-FR-RemyMultilingualNeural', 'fr-FR-VivienneMultilingualNeural'
FLO, SER = 'de-DE-FlorianMultilingualNeural', 'de-DE-SeraphinaMultilingualNeural'
ARD, GAD = 'id-ID-ArdiNeural', 'id-ID-GadisNeural'

# who: [(suara, rate%, pitchHz), ...]
EDGE_ID = {
    'N': [(ARD, -3, 0)], 'AR': [(ARD, 6, 22)], 'BA': [(ARD, 4, -12)], 'NA': [(GAD, 6, 12)],
    'RA': [(GAD, 14, 32)], 'FI': [(ARD, -6, 10)], 'TE': [(ARD, 4, -5)], 'SI': [(GAD, -8, -18)],
    'JO': [(ARD, -10, -45)], 'DA': [(ARD, -18, -55)], 'IJ': [(GAD, -4, -6)], 'IB': [(GAD, -6, -10)],
    'SN': [(GAD, -12, 14)],
}
EDGE_MULTI = {
    'N': [(AND, -2, 0), (ARD, -3, 0)], 'AR': [(BRI, 6, 14), (ARD, 6, 22)], 'BA': [(ARD, 4, -10)],
    'NA': [(AVA, 6, 4), (GAD, 6, 12)], 'RA': [(EMM, 14, 16), (GAD, 14, 32)], 'FI': [(FLO, -6, 4), (ARD, -6, 10)],
    'TE': [(REM, 4, -8), (ARD, 4, -5)], 'SI': [(VIV, -8, -12), (GAD, -8, -18)], 'JO': [(ARD, -10, -45)],
    'DA': [(ARD, -18, -55)], 'IJ': [(GAD, -4, -6)], 'IB': [(GAD, -6, -10)], 'SN': [(SER, -12, 8), (GAD, -12, 14)],
}
VOICE = EDGE_MULTI if VOICE_SET == 'multi' else EDGE_ID

def load_eleven_map():
    """voices.json: {"default": "ID_SUARA", "N": "ID_SUARA", "AR": "ID_SUARA", ...}"""
    try:
        with open('voices.json', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}
ELEVEN_MAP = load_eleven_map() if ELEVEN_KEY else {}

def style(text):
    rate = pitch = vol = 0
    letters = [c for c in text if c.isalpha()]
    if text.count('!') or (len(letters) > 3 and all(c.isupper() for c in letters)):
        rate, pitch, vol = rate + 8, pitch + 6, vol + 20
    if '?' in text:
        pitch += 4
    if '...' in text:
        rate -= 8
    return rate, pitch, vol

def fmt(v, unit):
    return f"{'+' if v >= 0 else '-'}{abs(int(v))}{unit}"

def _eleven(text, voice_id, path, narrator):
    body = json.dumps({'text': text, 'model_id': ELEVEN_MODEL,
                       'voice_settings': {'stability': 0.55 if narrator else 0.38, 'similarity_boost': 0.8,
                                          'style': 0.25 if narrator else 0.45, 'use_speaker_boost': True}}).encode()
    req = urllib.request.Request(f'{ELEVEN_BASE}/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128', data=body,
                                 headers={'xi-api-key': ELEVEN_KEY, 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    with open(path, 'wb') as f:
        f.write(data)

async def tts(text, who, path, sem):
    async with sem:
        vid = ELEVEN_MAP.get(who) or ELEVEN_MAP.get('default')
        if ELEVEN_KEY and vid:
            for k in range(3):
                try:
                    await asyncio.to_thread(_eleven, text, vid, path, who == 'N')
                    if os.path.getsize(path) > 1000:
                        print(f'  [{who}] ElevenLabs', flush=True)
                        return
                except urllib.error.HTTPError as e:
                    msg = e.read().decode('utf-8', 'ignore')[:200]
                    print(f'  [{who}] ElevenLabs HTTP {e.code}: {msg}', flush=True)
                    if e.code not in (429, 500, 502, 503):
                        break          # kunci salah, kuota habis, atau suara tidak boleh dipakai: pakai cadangan
                    await asyncio.sleep(3 * (k + 1))
                except Exception as e:
                    print(f'  [{who}] ElevenLabs gagal:', e, flush=True)
                    await asyncio.sleep(2)
        import edge_tts
        dr, dp, dv = style(text)
        letters = [c for c in text if c.isalpha()]
        spoken = text.lower().capitalize() if len(letters) > 3 and all(c.isupper() for c in letters) else text
        for voice, rate, pitch in (VOICE.get(who) or VOICE['N']):
            for _ in range(3):
                try:
                    await edge_tts.Communicate(spoken, voice, rate=fmt(max(-50, min(100, rate + dr)), '%'),
                                               pitch=fmt(pitch + dp, 'Hz'), volume=fmt(dv, '%')).save(path)
                    if os.path.getsize(path) > 1000:
                        print(f'  [{who}] {voice}', flush=True)
                        return
                except Exception as e:
                    print(f'  [{who}] {voice} gagal, coba lagi:', e, flush=True)
                    await asyncio.sleep(2)
    raise RuntimeError('Semua suara gagal untuk: ' + text)
