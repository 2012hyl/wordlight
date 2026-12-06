# -*- coding: utf-8 -*-
"""给全量词表生成音节/重音数据（来自音标），输出 data/pron.js

不调用模型：只按 IPA 的元音核切分音节，重音取 IPA 里的 ˈ 标记。
ability 保留人工写好的版本，不在此生成。
"""
import io, json, re

SRC = r'C:\Users\admin\Desktop\背单词\data\words.js'
OUT = r'C:\Users\admin\Desktop\背单词\data\pron.js'

VOWELS = set('aeiouæɑɒɔəɜɪʊʌɛɐɚɝ')
DIPH = {'eɪ', 'aɪ', 'ɔɪ', 'aʊ', 'əʊ', 'oʊ', 'ɪə', 'eə', 'ʊə', 'ɑɪ', 'ɑʊ'}
LONG = {'iː', 'uː', 'ɑː', 'ɔː', 'ɜː', 'eː'}

ONSET3 = {'str', 'spr', 'skr', 'spl', 'skw', 'skt'}
ONSET2 = {
    'pr', 'br', 'tr', 'dr', 'kr', 'gr', 'fr', 'θr', 'ʃr', 'vr',
    'pl', 'bl', 'kl', 'gl', 'fl', 'sl', 'ʃl',
    'sm', 'sn', 'sw', 'tw', 'kw', 'dw', 'θw',
    'sp', 'st', 'sk', 'sf',
    'pj', 'bj', 'mj', 'kj', 'fj', 'vj', 'hj', 'nj', 'lj',
    'tʃ', 'dʒ',
}


def nuclei(core):
    out, i = [], 0
    while i < len(core):
        two = core[i:i + 2]
        if two in DIPH:
            out.append((i, i + 2)); i += 2; continue
        if core[i] in VOWELS:
            j = i + 1
            if j < len(core) and core[j] == 'ː':
                j += 1
            out.append((i, j)); i = j; continue
        i += 1
    return out


def syllabify(ipa):
    ipa = ipa.strip().strip('/').strip()
    if not ipa:
        return [], None
    parts = ipa.split()
    chips = []
    stressed_chip = None
    total = 0
    for pid, part in enumerate(parts):
        stress_pos = part.find('ˈ')
        core = part.replace('ˈ', '').replace('ˌ', '')
        if stress_pos >= 0:
            removed = part[:stress_pos].count('ˈ') + part[:stress_pos].count('ˌ')
            core_pos = stress_pos - removed
        else:
            core_pos = -1

        nuc = nuclei(core)
        if not nuc:
            chips.append((core, False)); total += 1
            continue

        bounds = []
        for k in range(len(nuc) - 1):
            gs, ge = nuc[k][1], nuc[k + 1][0]
            cons = core[gs:ge]
            if not cons or len(cons) == 1:
                b = gs
            elif cons[-3:] in ONSET3:
                b = ge - 3
            elif cons[-2:] in ONSET2:
                b = ge - 2
            else:
                b = ge - 1
            bounds.append(b)

        syls, start = [], 0
        for b in bounds:
            syls.append(core[start:b]); start = b
        syls.append(core[start:])

        hi_idx = None
        if core_pos >= 0:
            for idx, (ns, ne) in enumerate(nuc):
                if ns >= core_pos:
                    hi_idx = idx; break
            if hi_idx is None:
                hi_idx = len(nuc) - 1

        for idx, s in enumerate(syls):
            chips.append((s, idx == hi_idx))
            if idx == hi_idx:
                stressed_chip = total + idx
        total += len(syls)

    short = ''
    if stressed_chip is not None:
        short = '重音在第 ' + str(stressed_chip + 1) + ' 个音节'
    return chips, short


src = io.open(SRC, encoding='utf-8').read()
arr = json.loads('[' + src.split('window.DW_WORDS = [', 1)[1].rsplit('];', 1)[0] + ']')

out = {}
for w in arr:
    if w['word'] == 'ability':
        continue
    chips, short = syllabify(w.get('ipa') or '')
    if not chips:
        continue
    out[w['word']] = {
        'syl': [{'t': t, 'hi': hi} for t, hi in chips],
        'short': short,
        'auto': True,
    }

body = ',\n'.join('  ' + json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False)
                  for k, v in out.items())
io.open(OUT, 'w', encoding='utf-8').write(
    '/* 由 gen_pron.py 从音标自动切分，仅作朗读节奏参考 */\n'
    'window.DW_PRON = {\n' + body + '\n};\n'
)
print('pron', len(out), 'bytes', len(body))
for k in ('about', 'computer', 'according', 'although', 'stomachache', 'hot-dog', 'academic'):
    if k in out:
        print(k, out[k]['short'], '|', ' . '.join(s['t'] for s in out[k]['syl']),
              '| hi', [i for i, s in enumerate(out[k]['syl']) if s['hi']])
