# -*- coding: utf-8 -*-
"""导出上海中考 1722 词（完整中文释义，多词性拆义项），生成 data/words.js

数据源：上海中考英语词汇2026/index.json（考点词表，CC BY 4.0 / word-atlas）
规则：本地重排 + 补丁表，不调用任何模型。
"""
import json, io, re

SRC = r'C:\Users\admin\Desktop\上海中考英语词汇2026\index.json'
OUT = r'C:\Users\admin\Desktop\背单词\data\words.js'

COLORS = {
    '教育': '#7D8CA6', '职场': '#B08968', '科技': '#6E8FA8', '科学': '#7F9A76',
    '环境': '#6FA08C', '健康': '#C08A7A', '社会': '#8E7FA8', '政法': '#8A8FA8',
    '经济': '#B59A6E', '媒体': '#A08FA8', '艺术': '#B58FA0', '旅行': '#7FA3A8',
    '城市': '#8A9A8F', '自然': '#6F9C86', '生活': '#6E9A8B', '情感': '#B57F88',
    '思维': '#958FAB', '运动': '#8FA86F', '历史': '#A88E6F',
}

WORD_RE = re.compile(r"^[a-z][a-z'’-]{1,20}$")
POS_RE = re.compile(r"^([a-z]{1,5}\.(?:\s*v\.)?)\s*(.+)$")
AMP_RE = re.compile(r'^&\s*([a-z]{1,5}\.)\s*(.+)$')

# 专名：允许首字母大写
PROPER = {'Christmas', 'London', 'Internet', 'Olympic', 'Pacific', 'Paris', 'Mr', 'Mrs'}

# 复合词行拆成两个独立词条（源数据里没有单独条目）
SPLIT = {
    'although/though': [
        ('although', '/ɔːlˈðəʊ/', 'conj.', '虽然，尽管'),
        ('though', '/ðəʊ/', 'conj.', '虽然；不过'),
    ],
    'anybody/anyone': [
        ('anybody', '/ˈenibɒdi/', 'pron.', '任何人'),
        ('anyone', '/ˈeniwʌn/', 'pron.', '任何人'),
    ],
    'bicycle/bike': [
        ('bicycle', '/ˈbaɪsɪkl/', 'n.', '自行车'),
        ('bike', '/baɪk/', 'n.', '自行车'),
    ],
    'everybody/everyone': [
        ('everybody', '/ˈevribɒdi/', 'pron.', '每人，人人'),
        ('everyone', '/ˈevriwʌn/', 'pron.', '每人，人人'),
    ],
    'somebody/someone': [
        ('somebody', '/ˈsʌmbədi/', 'pron.', '某人'),
        ('someone', '/ˈsʌmwʌn/', 'pron.', '某人'),
    ],
}

# 源数据里缺失/损坏的词条补丁
FIX_SENSES = {
    'can': [('modal v.', '能；会；可以'), ('n.', '罐头（美）')],
    'far': [('adj.', '远的'), ('adv.', '远地')],
    'born': [('v.', '出生（bear 的过去分词）')],
}

IPA_FIX = {
    'hot-dog': '/ˈhɒt dɒɡ/',
    'o’clock': '/əˈklɒk/',
    'stomachache': '/ˈstʌməkeɪk/',
}

SKIP_WORDS = {'A.M.', 'P.M.', 'P.E.'}   # 缩写：拼写判定不友好，暂不收录


def norm_zh(zh):
    """把 "aux .v." 这类缺陷归一成 "aux. v." """
    return re.sub(r'([a-z]{1,5})\s+\.\s*', r'\1. ', zh)


def parse_senses(zh):
    parts = [p.strip() for p in re.split('[；;]', norm_zh(zh or '')) if p.strip()]
    senses = []
    for p in parts:
        m = POS_RE.match(p)
        if not m:
            if senses:
                senses[-1]['zh'] += '；' + p
                continue
            return None
        pos, rest = m.group(1).strip(), m.group(2).strip()
        while True:
            m2 = AMP_RE.match(rest)
            if not m2:
                break
            pos = pos + ' & ' + m2.group(1)
            rest = m2.group(2).strip()
        senses.append({'pos': pos, 'zh': rest})
    return senses


d = json.load(io.open(SRC, encoding='utf-8'))
CEFR, TOPICS = d['cefr'], d['topics']

clean, seen, skipped = [], set(), []


def emit(word, ipa, senses, row, proper=False):
    if phrase_seen(word):
        return
    clean.append({
        'word': word,
        'ipa': ipa,
        'pos': senses[0]['pos'],
        'zh': '；'.join(s['zh'] for s in senses),
        'senses': senses,
        'cefr': CEFR[row[4]],
        'topic': TOPICS[row[5]][1],
        'color': COLORS.get(TOPICS[row[5]][1], '#9A9A92'),
        **({'proper': True} if proper else {}),
    })
    seen.add(word)


def phrase_seen(word):
    return word in seen


for row in d['words']:
    word, zh, ipa = row[1], row[2] or '', row[3] or ''
    topic_zh = TOPICS[row[5]][1]

    if word in SKIP_WORDS:
        skipped.append((word, 'abbrev'))
        continue

    if word in SPLIT:
        for w, ip, pos, meaning in SPLIT[word]:
            emit(w, ip, [{'pos': pos, 'zh': meaning}], row)
        continue

    proper = word in PROPER
    if not proper and not WORD_RE.match(word):
        skipped.append((word, 'word'))
        continue

    ipa = IPA_FIX.get(word, ipa)
    if not ipa:
        skipped.append((word, 'ipa'))
        continue

    senses = None
    if word in FIX_SENSES:
        senses = [{'pos': p, 'zh': z} for p, z in FIX_SENSES[word]]
    else:
        if zh.lstrip().startswith('.'):
            skipped.append((word, 'dot'))
            continue
        senses = parse_senses(zh)

    if not senses:
        skipped.append((word, 'parse'))
        continue

    emit(word, ipa, senses, row, proper)

body = ',\n'.join('  ' + json.dumps(w, ensure_ascii=False) for w in clean)
io.open(OUT, 'w', encoding='utf-8').write(
    '/* 上海中考英语词汇 2026 · 全量（释义来自考点词表，CC BY 4.0 / word-atlas） */\n'
    'window.DW_WORDS = [\n' + body + '\n];\n'
)
print('bank', len(clean), 'skipped', len(skipped), skipped)
assert len(clean) == 1724, len(clean)
print('written', OUT)
