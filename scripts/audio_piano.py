"""Calm piano score + voice mix with gentle ducking, driven by sound.json in the working folder.
Expects vo_raw.wav (the ElevenLabs voice, mono WAV) in the working folder. Writes mix_vo.wav and mix_music.wav.

sound.json (voice times, like video.json; see examples/sound.json):
  duration      video length in seconds          vo        voice offset (same as video.json)
  mood          "sad" (Am F C G) or "warm" (C G Am F)
  soft_until    voice time where the piano reaches full level
  melody_from   voice time where the right-hand melody starts
  ending_from   voice time where the progression turns to the resolving ending (Fmaj7 G C)
  cues          list of {type, t, ...}: gong | rain (dur) | swell (dur) | whoosh | heartbeat (count) | chime
"""
import json, numpy as np, wave
from scipy.signal import butter, sosfilt
CFG = json.load(open('sound.json'))
SR = 44100; DUR = CFG['duration']; N = int(SR * DUR); V = CFG.get('vo', 0.1)
rng = np.random.default_rng(11)
def tt(d): return np.arange(int(d * SR)) / SR
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
def add(buf, x, t0, g=1.0):
    i = int(t0 * SR)
    if i < 0 or i >= len(buf): return
    x = x[:len(buf) - i]; buf[i:i + len(x)] += g * x

def piano(m, d=3.5, vel=1.0):
    f = mtof(m); t = tt(d)
    x = np.zeros_like(t)
    for h, (amp, dec) in enumerate(((1.0, 1.6), (0.45, 0.9), (0.22, 0.6), (0.12, 0.4), (0.06, 0.3)), 1):
        x += amp * np.sin(2 * np.pi * f * h * t * (1 + 0.0004 * h * h)) * np.exp(-t / (dec * (1.2 if m < 60 else 1.0)))
    x *= np.minimum(t / 0.004, 1) * vel
    x += 0.02 * vel * lp(rng.standard_normal(len(t)), 3000) * np.exp(-t / 0.02)
    return lp(x, 4500)

def pad(ms, d):
    t = tt(d); x = np.zeros_like(t)
    for m in ms:
        for det in (-0.12, 0.0, 0.12):
            ph = 2 * np.pi * mtof(m + det) * t
            x += (2 * ((ph / (2 * np.pi)) % 1) - 1) * 0.33
    env = np.minimum(t / 1.5, 1) * np.minimum((d - t) / 1.5, 1)
    return lp(x * env, 900) / len(ms)

music = np.zeros(N)
beat = 60 / 66; bar = 4 * beat
SAD = [[45, 57, 60, 64], [41, 53, 57, 60], [48, 55, 60, 64], [43, 55, 59, 62]]      # Am F C G
WARM = [[48, 55, 60, 64], [43, 55, 59, 62], [45, 57, 60, 64], [41, 53, 57, 60]]     # C G Am F
prog = WARM if CFG.get('mood') == 'warm' else SAD
end_prog = [[41, 53, 57, 60, 64], [43, 55, 59, 62], [48, 55, 60, 64, 67], [48, 55, 60, 64, 67]]  # Fmaj7 G C C
mel_a = [76, None, 74, 72, None, 71, 72, None]
mel_b = [72, 74, 76, None, 79, 76, 74, None]
SOFT, MEL, END = CFG.get('soft_until', 15), CFG.get('melody_from', 22), CFG.get('ending_from', DUR - 10)
t0 = 0.6; b = 0
while t0 < DUR - 1.0:
    vt = t0 - V; ending = vt > END
    chord = (end_prog if ending else prog)[b % 4]
    soft = 0.55 if vt < SOFT * 0.4 else (0.8 if vt < SOFT else 1.0)
    add(music, piano(chord[0] - 12, 4.5, 0.55 * soft), t0, 0.22)
    add(music, piano(chord[0], 4.0, 0.4 * soft), t0, 0.18)
    arp = chord[1:] + chord[1:][::-1]
    for i in range(8):
        n = arp[i % len(arp)] + (12 if (ending and i % 4 == 2) else 0)
        add(music, piano(n, 2.2, 0.35 * soft * (1.0 if i % 2 == 0 else 0.7)), t0 + i * beat / 2 + rng.uniform(0, 0.012), 0.11)
    if vt > MEL:
        for i, n in enumerate(mel_b if (ending or b % 2) else mel_a):
            if n: add(music, piano(n, 2.5, 0.5), t0 + i * beat / 2 + 0.01, 0.10)
    add(music, pad([m + 12 for m in chord[1:]], bar + 1.0), t0 - 0.2, 0.06 * (0.6 if vt < SOFT else 1.0))
    t0 += bar; b += 1
cr = (rng.random(N) > 0.9995) * rng.uniform(-1, 1, N)          # vinyl crackle and room tone
music += lp(cr, 2500) * 0.12 + lp(rng.standard_normal(N), 600) * 0.0025
for c in CFG.get('cues', []):
    ty, at = c['type'], c['t'] + V
    if ty == 'gong':        # the key word lands: one low gong
        t = tt(4.0)
        add(music, sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) * g for f, d, g in ((55, 2.5, 1), (110.5, 1.8, 0.5), (166, 1.0, 0.3), (227, 0.6, 0.2))), at, 0.28)
    elif ty == 'rain':
        rd = c.get('dur', 6.0); t = tt(rd)
        rx = bp(rng.standard_normal(len(t)), 800, 6000) * 0.5 + lp(rng.standard_normal(len(t)), 400) * 0.6
        dr = (rng.random(len(t)) > 0.9985) * rng.uniform(-1, 1, len(t))
        add(music, (rx + hp(dr, 2000) * 2) * np.minimum(t / 0.8, 1) * np.minimum((rd - t) / 1.2, 1), at, 0.05)
    elif ty == 'swell':     # warm lift under a turning point
        d = c.get('dur', 3.0); t = tt(d); add(music, pad([72, 76, 79, 84], d) * 1.4 * np.sin(np.pi * t / d), at, 0.12)
    elif ty == 'whoosh':    # a card or title slides in
        t = tt(0.6); add(music, bp(rng.standard_normal(len(t)), 500, 3000) * np.sin(np.pi * t / 0.6) ** 2, at, 0.05)
    elif ty == 'heartbeat':
        for k in range(c.get('count', 8)):
            t = tt(0.25); hb = np.sin(2 * np.pi * np.cumsum(45 + 40 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.07)
            add(music, lp(hb, 200), at + k * 1.05, 0.22); add(music, lp(hb, 200), at + k * 1.05 + 0.2, 0.14)
    elif ty == 'chime':     # small light / hope moment
        for i, n in enumerate((84, 88, 91)): add(music, piano(n, 3.0, 0.5), at + i * 0.12, 0.1)
fo = int((DUR - 1.6) * SR); music[fo:] *= np.linspace(1, 0, N - fo)
music = np.tanh(music * 1.4) * 0.8

w = wave.open('vo_raw.wav'); vo = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.0
v = np.zeros(N); i0 = int(V * SR); v[i0:i0 + len(vo)] = vo[:N - i0]
v = hp(v, 80); act = np.abs(v) > 0.01; v *= 0.17 / np.sqrt(np.mean(v[act] ** 2))
e = np.convolve(np.abs(v), np.ones(int(0.3 * SR)) / int(0.3 * SR), 'same'); e = np.clip(e / 0.05, 0, 1)
def wr(p, x):
    st = (np.clip(np.stack([x, x], 1), -1, 1) * 32767).astype(np.int16)
    o = wave.open(p, 'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes(st.tobytes()); o.close()
wr('mix_vo.wav', np.tanh((v + music * 0.55 * (1 - 0.35 * e)) * 1.05) * 0.93)
wr('mix_music.wav', music * 0.9)
print('mix_vo.wav and mix_music.wav written')
