# 効果音を計算で作って WAV に書き出す。
# 使い方: python tools/sfx/make_sfx.py Assets/Audio/Sfx
#
# 素材を借りずに済ませるため、正弦波と短い雑音だけで作っている。
# 音を変えたいときは下の数字を変えて作り直す。Unity は同じファイル名なら設定を引き継ぐ。
import os, sys, wave
import numpy as np

RATE = 44100


def t(seconds):
    return np.arange(int(RATE * seconds)) / RATE


def tone(freq, seconds, decay, harmonics=(1.0, 0.25, 0.08)):
    """減衰する音。freq は数字か、時間ごとの周波数の配列"""
    x = t(seconds)
    f = np.full_like(x, freq) if np.isscalar(freq) else freq
    phase = 2 * np.pi * np.cumsum(f) / RATE
    y = sum(a * np.sin(phase * (i + 1)) for i, a in enumerate(harmonics))
    return y * np.exp(-x / decay)


def sweep(f0, f1, seconds):
    x = t(seconds)
    return f0 * (f1 / f0) ** (x / seconds)


def fade(y, attack=0.004, release=0.01):
    """出だしと終わりのプチッという雑音を消す"""
    a = int(RATE * attack); r = int(RATE * release)
    y = y.copy()
    y[:a] *= np.linspace(0, 1, a)
    y[-r:] *= np.linspace(1, 0, r)
    return y


def mix(length, parts):
    out = np.zeros(int(RATE * length))
    for start, y in parts:
        i = int(RATE * start)
        out[i:i + len(y)] += y[:len(out) - i]
    return out


def rumble(rng, seconds, bands):
    """雑音を高さの帯に分けて重ねる。bands は (下の Hz, 上の Hz, 大きさ, 減る速さ)。高い帯を速く消すと、遠ざかる爆発になる"""
    x = t(seconds)
    spec = np.fft.rfft(rng.standard_normal(len(x)))
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    out = np.zeros(len(x))
    for low, high, level, decay in bands:
        # 帯のふちをなだらかにする。切り立てると笛のような音が混じる
        y = np.fft.irfft(spec / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4), len(x))
        out += y / np.sqrt(np.mean(y ** 2)) * level * np.exp(-x / decay)
    return out


def save(folder, name, y, peak, channels=1, release=0.01):
    """channels=2 は左右に同じ音を入れる。ブラウザはモノラルを measure.py の値より3dB 大きく鳴らすので、大きさを合わせたい音に使う"""
    y = fade(y, release=release)
    y = y / np.max(np.abs(y)) * peak
    path = os.path.join(folder, name + '.wav')
    with wave.open(path, 'wb') as w:
        w.setnchannels(channels); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(np.repeat((y * 32767).astype('<i2'), channels).tobytes())
    print('%-12s %4d ms  peak %.2f' % (name, len(y) * 1000 // RATE, np.max(np.abs(y))))


def main(folder):
    os.makedirs(folder, exist_ok=True)
    rng = np.random.default_rng(1)

    # 着地: 低い音が下がりながらすぐ消える。足音より重く、爆発より軽く
    thump = tone(sweep(170, 70, 0.09), 0.09, 0.03, (1.0, 0.3))
    tick = rng.standard_normal(int(RATE * 0.012)) * np.exp(-t(0.012) / 0.003) * 0.25
    save(folder, 'land', mix(0.09, [(0, thump), (0, tick)]), 0.55)

    # スイッチを入れる: 2音で上がる。切る: 同じ2音で下がる
    lo, hi = 659.3, 987.8       # ミとシ
    save(folder, 'switch_on', mix(0.26, [(0, tone(lo, 0.08, 0.035)), (0.06, tone(hi, 0.2, 0.06))]), 0.5)
    save(folder, 'switch_off', mix(0.26, [(0, tone(hi, 0.08, 0.035)), (0.06, tone(lo, 0.2, 0.06))]), 0.42)

    # ゴール: ド・ミ・ソ・ドを続けて鳴らし、響きを重ねる
    notes = [523.3, 659.3, 784.0, 1046.5]
    save(folder, 'goal', mix(0.9, [(i * 0.075, tone(f, 0.6, 0.16)) for i, f in enumerate(notes)]), 0.5)

    # 扉に入る: 下から上へ滑る音
    rise = tone(sweep(330, 990, 0.22), 0.22, 0.12, (1.0, 0.2))
    save(folder, 'door', rise * np.minimum(1, t(0.22) / 0.03), 0.45)

    # メニューの決定: ごく短い1音
    # ほかの音より5dBほど小さく測れたので、山を 0.4 から 0.6 に上げた（2026-12-23。tools/sfx/measure.py）
    save(folder, 'select', tone(880, 0.07, 0.025), 0.6)

    # ジャンプ: 丸い音が「ポワッ」と上がって消える。何度も鳴るので短くし、700Hz より上へは行かせない
    x = t(0.24)
    pitch = 300 + 340 * (1 - np.exp(-x / 0.07))
    hop = tone(pitch, 0.24, 0.16, (1.0, 0.18, 0.04)) * np.minimum(1, x / 0.012)
    save(folder, 'jump', hop, 0.34, channels=2, release=0.09)

    # やられた: 短い破裂のすぐ後に、低い爆発がふくらんで遠ざかる
    # 種を分けてあるので、ここを変えてもほかの音は変わらない
    rng = np.random.default_rng(7)
    x = t(2.8)
    swell = 0.12 + 0.88 * np.clip((x - 0.05) / 0.09, 0, 1) ** 2
    boom = tone(35 + 75 * np.exp(-x / 0.22), 2.8, 0.42, (1.0, 0.45, 0.2)) * swell * 0.9
    blast = rumble(rng, 2.8, [(30, 180, 0.42, 0.75), (180, 600, 0.17, 0.5), (600, 2200, 0.05, 0.22)]) * swell
    crack = rumble(rng, 0.09, [(500, 4000, 0.5, 0.018)])
    # 大きい所をなだらかにつぶす。山だけが飛び出さず、小さいスピーカーでも低い音が聞こえる
    save(folder, 'death', np.tanh(1.3 * mix(2.8, [(0, boom), (0, blast), (0, crack)])), 0.33, channels=2, release=0.5)


if __name__ == '__main__':
    main(sys.argv[1])
