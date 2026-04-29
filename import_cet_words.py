"""
将四六级词汇导入 eng-learning 数据库
- 若单词已存在则跳过（避免覆盖已有数据）
- 新增 level 字段标记词汇级别 (CET4 / CET6)
- 批量提交，速度快
- 自动进行词根分类
"""
import json
import sys
import os

# 确保在项目根目录运行
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from models import db, Word, WordRoot


# 常用前缀列表（来自 routes/words.py）
PREFIXES = ['un', 're', 'in', 'im', 'dis', 'pre', 'post', 'over', 'under',
           'out', 'sub', 'super', 'inter', 'trans', 'anti', 'auto', 'co',
           'counter', 'de', 'ex', 'fore', 'mid', 'mis', 'non', 'semi',
           'pro', 'tele', 'mini', 'macro', 'micro', 'multi', 'bi', 'tri',
           'ab', 'ac', 'ad', 'af', 'ag', 'al', 'an', 'ap', 'as', 'at',
           'com', 'con', 'cor', 'col', 'ob', 'op', 'of', 'per', 'pur']

# 常用后缀列表
SUFFIXES = ['tion', 'sion', 'ment', 'ness', 'able', 'ible', 'ful', 'less',
           'ous', 'ive', 'al', 'ial', 'ent', 'ant', 'ary', 'ery', 'ory',
           'ing', 'ed', 'er', 'est', 'ly', 'ity', 'ence', 'ance', 'ure',
           'ate', 'ize', 'ise', 'fy', 'en', 'dom', 'ship', 'ism', 'ist',
           'ous', 'ious', 'eous', 'ous', 'ness', 'ment', 'ing', 'tion',
           'sion', 'ty', 'ry', 'ery', 'ary', 'ory', 'er', 'or', 'ist',
           'ism', 'ity', 'ance', 'ence', 'ive', 'ful', 'less', 'ous']


def auto_split_word(word):
    """
    自动拆分单词为前缀、词根、后缀
    优先匹配已知词根库
    """
    prefix = ''
    root = word
    suffix = ''

    # 预处理：转小写
    word_lower = word.lower()

    # 匹配前缀
    for p in sorted(PREFIXES, key=len, reverse=True):
        if word_lower.startswith(p) and len(word_lower) > len(p) + 2:
            prefix = p
            root = word_lower[len(p):]
            break

    # 匹配后缀
    for s in sorted(SUFFIXES, key=len, reverse=True):
        if root.endswith(s) and len(root) > len(s) + 1:
            suffix = s
            root = root[:-len(s)]
            break

    # 尝试匹配已知词根库（如果root仍然有效）
    if root and len(root) >= 3:
        known_root = WordRoot.query.filter(WordRoot.root == root).first()
        if known_root:
            pass  # 已在词根库中

    return prefix, root, suffix

def import_words(json_file, level_tag):
    with open(json_file, 'r', encoding='utf-8') as f:
        words_data = json.load(f)
    
    print(f"\n[{level_tag}] 共 {len(words_data)} 个词汇准备导入...")
    
    app = create_app()
    with app.app_context():
        added = 0
        skipped = 0
        updated = 0
        classified = 0

        for batch_start in range(0, len(words_data), 200):
            batch = words_data[batch_start:batch_start+200]
            
            for item in batch:
                word_str = item.get('word', '').strip()
                if not word_str:
                    continue

                existing = Word.query.filter_by(word=word_str).first()
                if existing:
                    # 如果已存在但没有 level 信息，尝试更新 level
                    # 检查 level 字段是否存在
                    if hasattr(existing, 'level') and not existing.level:
                        existing.level = level_tag
                        updated += 1
                    else:
                        skipped += 1
                    continue

                translation = item.get('translation', '')
                phonetic = item.get('phonetic', '')
                example = item.get('example', '')
                example_translation = item.get('example_translation', '')

                # 自动拆分词根结构
                prefix, root, suffix = auto_split_word(word_str)
                if root:
                    classified += 1

                new_word = Word(
                    word=word_str,
                    prefix=prefix,
                    root=root,
                    suffix=suffix,
                    translation=translation,
                    phonetic=phonetic,
                    example=example,
                    example_translation=example_translation,
                )
                # 如果模型有 level 字段则设置
                if hasattr(new_word, 'level'):
                    new_word.level = level_tag
                
                db.session.add(new_word)
                added += 1

            db.session.commit()
            progress = min(batch_start + 200, len(words_data))
            print(f"  进度: {progress}/{len(words_data)}", end='\r')

        print(f"\n  完成: 新增 {added} 个, 词根分类 {classified} 个, 跳过(已存在) {skipped} 个, 更新level {updated} 个")
        return added, skipped


if __name__ == '__main__':
    print("=" * 50)
    print("英语四六级词汇批量导入工具")
    print("=" * 50)

    # 检查文件是否存在
    for f in ['CET4_words.json', 'CET6_words.json']:
        if not os.path.exists(f):
            print(f"ERROR: {f} 不存在，请先运行 download_words.py")
            sys.exit(1)

    # 导入四级
    add4, skip4 = import_words('CET4_words.json', 'CET4')
    
    # 导入六级
    add6, skip6 = import_words('CET6_words.json', 'CET6')

    print("\n" + "=" * 50)
    print(f"全部完成！")
    print(f"  四级(CET4): 新增 {add4} 个")
    print(f"  六级(CET6): 新增 {add6} 个")
    print(f"  共跳过重复: {skip4 + skip6} 个")
    print("=" * 50)
