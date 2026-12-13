"""Map a script to an ElevenLabs voice file without speech recognition.
1) finds pauses (energy gaps >= 0.16 s), 2) splits the script words into those speech segments with a
dynamic-programming fit on syllable counts (prefers cuts at punctuation), 3) writes the blocks (one per segment)
into video.json (or blocks.json if there is no video.json). Always check the printed table and edit by hand.
Usage: python3 align_words.py vo_raw.wav script.txt
"""
import sys, re, json, wave
import numpy as np
wav, txtf = sys.argv[1], sys.argv[2]
w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.0; sr = w.getframerate()
hop = int(0.02 * sr); n = len(x) // hop
db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-6)
th = np.percentile(db, 15) + 4
low = db < th; gaps = []; s = None
for i, l in enumerate(low):
    if l and s is None: s = i
    if not l and s is not None:
        if i - s >= 8: gaps.append((s * 0.02, i * 0.02))
        s = None
segs = []; p = 0.0
for a, b in gaps:
    if a > p: segs.append((p, a))
    p = b
segs.append((p, n * 0.02))
segs = [sg for sg in segs if sg[1] - sg[0] > 0.25]
words = open(txtf).read().split()
syl = [max(1, len(re.findall(r'[aiueo]+', w_.lower()))) for w_ in words]
punct = [w_[-1] in '.,?!"”' for w_ in words]
N, S_ = len(words), len(segs)
rate = sum(syl) / sum(b - a for a, b in segs)
cs = np.concatenate([[0], np.cumsum(syl)])
INF = 1e18; dp = np.full((S_ + 1, N + 1), INF); bk = np.zeros((S_ + 1, N + 1), int); dp[0, 0] = 0
for k in range(1, S_ + 1):
    d = segs[k - 1][1] - segs[k - 1][0]
    for j in range(1, N + 1):
        for i in range(max(0, j - 16), j):
            if dp[k - 1, i] >= INF: continue
            c = (((cs[j] - cs[i]) / rate - d) / max(d, 0.5)) ** 2 + (0 if punct[j - 1] else 1.5)
            if dp[k - 1, i] + c < dp[k, j]: dp[k, j] = dp[k - 1, i] + c; bk[k, j] = i
j = N; groups = []
for k in range(S_, 0, -1):
    i = bk[k, j]; groups.append((i, j)); j = i
groups = groups[::-1]
blocks = []
for (i, j), (a, b) in zip(groups, segs):
    t = ' '.join(words[i:j]); print(f'{a:6.2f}-{b:6.2f}  {t}')
    blocks.append([[round(a, 2), round(b, 2), t]])
import os
if os.path.exists('video.json'):
    cfg = json.load(open('video.json')); cfg['blocks'] = blocks
    json.dump(cfg, open('video.json', 'w'), ensure_ascii=False, indent=1)
    print('\nblocks written into video.json. Merge short segments into one block, and mark gold words with *word*.')
else:
    json.dump(blocks, open('blocks.json', 'w'), ensure_ascii=False, indent=1)
    print('\nblocks.json written. Paste it into video.json as "blocks". Merge short segments, mark gold words with *word*.')
