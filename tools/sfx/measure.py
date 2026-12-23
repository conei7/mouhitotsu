# 音の大きさを測って並べる。耳の感じ方に合わせた重み（ITU-R BS.1770 の K 特性）を掛けてから測る。
# 使い方（プロジェクトのフォルダで）: python tools/sfx/measure.py
#   一瞬: いちばん大きい 0.1 秒の大きさ。短い効果音どうしはこの列で比べる
#   全体: 0.4 秒の窓で見た、いちばん大きい所。長い音と BGM を比べる列
#   倍率: AudioManager の「音ごとの倍率」。BGM は初めの音量 0.7
# ffmpeg が要る。
import os
import re
import subprocess

import numpy as np
from scipy.signal import lfilter

RATE = 48000
SOUNDS = [('ジャンプ', 'jump_se_kaihen.wav', 'jumpVolume'), ('着地', 'Sfx/land.wav', None),
          ('スイッチ入', 'Sfx/switch_on.wav', None), ('スイッチ切', 'Sfx/switch_off.wav', None),
          ('扉', 'Sfx/door.wav', 'doorVolume'), ('決定', 'Sfx/select.wav', None),
          ('ゴール', 'Sfx/goal.wav', None), ('やられた', '爆発1.mp3', None), ('BGM', 'mouhitotsu.wav', 'bgmVolume')]


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(RATE), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<f4').reshape(-1, 2).astype(float)


def weighted(x):
    """BS.1770 の K 特性（48kHz の係数）"""
    x = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    return lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], x, axis=0)


def loudest(x, seconds):
    n = int(RATE * seconds)
    x = np.vstack([np.zeros((n, 2)), x, np.zeros((n, 2))])
    power = np.cumsum((x ** 2).sum(axis=1))
    return -0.691 + 10 * np.log10(np.max(power[n:] - power[:-n]) / n + 1e-12)


def main():
    # 場面に値があればそちら、無ければスクリプトの初めの値
    script = open('Assets/Scripts/Audio/AudioManager.cs', encoding='utf-8').read()
    scene = open('Assets/Scenes/TitleScene.unity', encoding='utf-8').read()
    print('音          一瞬    全体    山     倍率   倍率を掛けた一瞬 / 全体')
    for name, file, key in SOUNDS:
        x = load(os.path.join('Assets/Audio', file))
        k = weighted(x)
        a, b, peak = loudest(k, 0.1), loudest(k, 0.4), 20 * np.log10(np.abs(x).max())
        found = key and (re.search(r'\b%s: ([\d.]+)' % key, scene) or re.search(r'float %s = ([\d.]+)f' % key, script))
        gain = float(found.group(1)) if found else 1.0
        g = 20 * np.log10(gain)
        print('%-9s %6.1f  %6.1f  %6.1f  %4.2f  %6.1f / %6.1f   %.2f秒' % (name, a, b, peak, gain, a + g, b + g, len(x) / RATE))


if __name__ == '__main__':
    main()
