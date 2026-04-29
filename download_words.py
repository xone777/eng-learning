"""
下载四六级词汇ZIP包 + 解析导入数据库
数据源: Gitee panshaojun/dict
"""
import requests
import zipfile
import json
import io
import time
import sys

BASE_URL = "https://gitee.com/panshaojun/dict/raw/master/book/"

# 要下载的词汇包
FILES = {
    "CET4": [
        "1521164649209_CET4_1.zip",   # 四级真题核心词 1162词
        "1521164635506_CET4_2.zip",   # 四级英语词汇 3739词
        "1521164643060_CET4_3.zip",   # 新东方四级 2607词
    ],
    "CET6": [
        "1521164668667_CET6_1.zip",   # 六级词汇
        "1524052554766_CET6_2.zip",   # 六级词汇
        "1521164633851_CET6_3.zip",   # 六级词汇
    ]
}


def download_and_parse(url, filename):
    """下载ZIP并解析JSONL"""
    print(f"  Downloading {filename}...")
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        if r.status_code != 200:
            print(f"  ERROR: HTTP {r.status_code}")
            return []
        
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            json_files = [n for n in z.namelist() if n.endswith('.json')]
            if not json_files:
                print(f"  ERROR: No JSON file in zip")
                return []
            raw = z.read(json_files[0]).decode('utf-8')
        
        words = []
        lines = [l for l in raw.strip().split('\n') if l.strip()]
        for line in lines:
            try:
                entry = json.loads(line)
                word_obj = entry['content']['word']
                wc = word_obj.get('content', {})
                
                head_word = entry.get('headWord', '').strip()
                if not head_word:
                    continue
                
                # 获取释义（合并所有词性）
                trans_list = wc.get('trans', [])
                translations = []
                pos_list = []
                for t in trans_list:
                    cn = t.get('tranCn', '').strip()
                    pos = t.get('pos', '').strip()
                    if cn:
                        if pos:
                            translations.append(f"{pos}. {cn}")
                            pos_list.append(pos)
                        else:
                            translations.append(cn)
                translation = '；'.join(translations) if translations else ''
                
                # 音标
                usphone = word_obj.get('usphone') or word_obj.get('content', {}).get('usphone') or ''
                ukphone = word_obj.get('ukphone') or word_obj.get('content', {}).get('ukphone') or ''
                phonetic = f"[{usphone}]" if usphone else (f"[{ukphone}]" if ukphone else '')
                
                # 例句
                sentences = wc.get('sentence', {}).get('sentences', [])
                example = sentences[0].get('sContent', '') if sentences else ''
                example_translation = sentences[0].get('sCn', '') if sentences else ''
                
                words.append({
                    'word': head_word,
                    'translation': translation,
                    'phonetic': phonetic,
                    'example': example,
                    'example_translation': example_translation,
                    'book_id': entry.get('bookId', ''),
                })
            except Exception as e:
                continue
        
        print(f"  Parsed {len(words)} words from {json_files[0]}")
        return words
    except Exception as e:
        print(f"  ERROR: {e}")
        return []


if __name__ == '__main__':
    for level, file_list in FILES.items():
        print(f"\n=== {level} ===")
        all_words = {}
        for fname in file_list:
            url = BASE_URL + fname
            words = download_and_parse(url, fname)
            for w in words:
                if w['word'] not in all_words:
                    all_words[w['word']] = w
            time.sleep(0.5)
        print(f"  Total unique words in {level}: {len(all_words)}")
        # 保存为JSON
        out_file = f"{level}_words.json"
        with open(out_file, 'w', encoding='utf-8') as f:
            json.dump(list(all_words.values()), f, ensure_ascii=False, indent=2)
        print(f"  Saved to {out_file}")
