"""
单词词根批量分类脚本
- 为已导入但未分类的单词进行词根分类
- 支持增量更新（只处理 root 为空的单词）
"""
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from models import db, Word, WordRoot


# 核心词根库（精选常见词根，覆盖CET4/6高频词）
CORE_ROOTS = [
    ('act', '行动'), ('cap', '拿'), ('cept', '拿'), ('clud', '关闭'),
    ('cred', '相信'), ('cur', '跑'), ('dict', '说'), ('duc', '引导'),
    ('fact', '做'), ('fect', '做'), ('fid', '相信'), ('fin', '结束'),
    ('firm', '坚定'), ('fix', '固定'), ('form', '形式'), ('fort', '强'),
    ('frag', '破'), ('fuse', '流'), ('gen', '产生'), ('grad', '步'),
    ('graph', '写'), ('gress', '走'), ('hibit', '持有'), ('ject', '投掷'),
    ('lect', '选择'), ('leg', '法律'), ('loc', '地方'), ('log', '说'),
    ('mand', '命令'), ('man', '手'), ('medi', '中间'), ('merg', '沉'),
    ('mit', '发送'), ('mod', '方式'), ('mov', '移动'), ('mot', '移动'),
    ('norm', '规范'), ('nov', '新'), ('oper', '工作'), ('opt', '选择'),
    ('part', '部分'), ('pass', '通过'), ('pend', '悬挂'), ('pet', '追求'),
    ('phon', '声音'), ('plic', '折叠'), ('port', '搬运'), ('pos', '放'),
    ('press', '压'), ('prim', '第一'), ('pris', '拿'), ('prob', '证明'),
    ('puls', '推'), ('purchas', '购买'), ('quest', '询问'), ('ceive', '拿'),
    ('reg', '统治'), ('scrib', '写'), ('sist', '站立'), ('spec', '看'),
    ('spect', '看'), ('struct', '建造'), ('tain', '握'), ('tend', '伸展'),
    ('tract', '拉'), ('vent', '来'), ('vert', '转'), ('vid', '看'),
    ('vis', '看'), ('voc', '声音'), ('volv', '滚'), ('vol', '意志'),
    ('capit', '头'), ('centr', '中心'), ('chron', '时间'), ('civ', '公民'),
    ('clar', '清楚'), ('clud', '关闭'), ('corp', '身体'), ('cosm', '宇宙'),
    ('counter', '反对'), ('de', '向下'), ('di', '二'), ('dia', '穿过'),
    ('dis', '不'), ('em', '使'), ('en', '使'), ('epi', '在上'),
    ('equ', '相等'), ('ex', '外'), ('extro', '外'), ('homo', '同'),
    ('hyper', '上'), ('hypo', '下'), ('il', '不'), ('im', '不'),
    ('in', '内'), ('inter', '之间'), ('intro', '内'), ('macro', '大'),
    ('mal', '坏'), ('mega', '大'), ('micro', '小'), ('mis', '错误'),
    ('mono', '一'), ('multi', '多'), ('non', '不'), ('omni', '全'),
    ('out', '外'), ('over', '过'), ('pan', '全'), ('para', '旁边'),
    ('per', '每'), ('peri', '周围'), ('poly', '多'), ('post', '后'),
    ('pre', '前'), ('pro', '前'), ('proto', '原始'), ('pseudo', '伪'),
    ('quadri', '四'), ('re', '再'), ('retro', '后'), ('semi', '半'),
    ('sub', '下'), ('super', '上'), ('supra', '上'), ('syn', '同'),
    ('tele', '远'), ('trans', '横跨'), ('tri', '三'), ('ultra', '超'),
    ('un', '不'), ('under', '下'), ('uni', '一'), ('vice', '副'),
]


# 常用前缀
PREFIXES = [
    'anti', 'auto', 'counter', 'de', 'dis', 'ex', 'extra', 'il', 'im',
    'in', 'inter', 'mid', 'mis', 'non', 'over', 'out', 'post', 'pre',
    'pro', 're', 'semi', 'sub', 'super', 'trans', 'un', 'under',
    'anti', 'arch', 'bene', 'bi', 'co', 'com', 'con', 'contra', 'cyber',
]


# 常用后缀
SUFFIXES = [
    'able', 'al', 'ance', 'ation', 'ence', 'ent', 'er', 'ern', 'ese',
    'ess', 'ful', 'fy', 'ia', 'ial', 'ian', 'ic', 'ical', 'ing', 'ion',
    'ious', 'ish', 'ism', 'ist', 'ity', 'ive', 'ize', 'less', 'ling',
    'ly', 'ment', 'ness', 'oid', 'ology', 'or', 'ory', 'osis', 'ous',
    'ship', 'sis', 'sion', 'tion', 'ture', 'ty', 'ure', 'ward', 'wise',
]


def auto_split_word(word):
    """自动拆分单词为前缀、词根、后缀"""
    word_lower = word.lower()
    prefix = ''
    root = word_lower
    suffix = ''

    # 1. 匹配前缀
    for p in sorted(PREFIXES, key=len, reverse=True):
        if word_lower.startswith(p) and len(word_lower) > len(p) + 2:
            prefix = p
            root = word_lower[len(p):]
            break

    # 2. 匹配后缀
    for s in sorted(SUFFIXES, key=len, reverse=True):
        if root.endswith(s) and len(root) > len(s) + 1:
            suffix = s
            root = root[:-len(s)]
            break

    # 3. 匹配已知词根
    matched_root = None
    if len(root) >= 3:
        # 先尝试精确匹配
        for r, _ in CORE_ROOTS:
            if root == r:
                matched_root = r
                break
        
        # 再尝试前缀匹配（如 spect 在 inspect 中）
        if not matched_root:
            for r, _ in CORE_ROOTS:
                if root.startswith(r) and len(r) >= 4:
                    matched_root = r
                    break
        
        # 最后尝试后缀匹配
        if not matched_root:
            for r, _ in CORE_ROOTS:
                if root.endswith(r) and len(r) >= 4:
                    matched_root = r
                    break
    
    if matched_root:
        root = matched_root

    return prefix, root, suffix


def sync_roots_to_db():
    """同步词根到数据库"""
    app = create_app()
    with app.app_context():
        added = 0
        for root, desc in CORE_ROOTS:
            existing = WordRoot.query.filter_by(root=root).first()
            if not existing:
                db.session.add(WordRoot(root=root, description=desc))
                added += 1
        db.session.commit()
        print(f'词根库同步完成: 新增 {added} 条')


def classify_words(mode='all'):
    """
    批量分类单词
    mode: 'all' - 分类所有未分类单词
          'empty' - 只分类root为空的单词
    """
    app = create_app()
    with app.app_context():
        # 查询待分类单词
        if mode == 'empty':
            words = Word.query.filter(Word.root == '').all()
        else:
            words = Word.query.filter(
                db.or_(Word.root == '', Word.root == None)
            ).all()
        
        total = len(words)
        print(f'待分类单词: {total} 个')
        
        if total == 0:
            print('没有需要分类的单词')
            return
        
        classified = 0
        updated = 0
        
        for w in words:
            prefix, root, suffix = auto_split_word(w.word)
            
            changed = False
            if prefix and not w.prefix:
                w.prefix = prefix
                changed = True
            if root and not w.root:
                w.root = root
                changed = True
            if suffix and not w.suffix:
                w.suffix = suffix
                changed = True
            
            if changed:
                updated += 1
                if root:
                    classified += 1
            
            # 每100个提交一次
            if updated % 100 == 0:
                db.session.commit()
                print(f'  进度: {updated}/{total}', end='\r')
        
        db.session.commit()
        print(f'\n完成! 分类 {classified} 个, 更新 {updated} 个')


def show_stats():
    """显示统计信息"""
    app = create_app()
    with app.app_context():
        total = Word.query.count()
        with_root = Word.query.filter(Word.root != '').count()
        empty_root = Word.query.filter(
            db.or_(Word.root == '', Word.root == None)
        ).count()
        
        print(f'\n=== 词根分类统计 ===')
        print(f'总单词数: {total}')
        print(f'已分类(root非空): {with_root} ({with_root/total*100:.1f}%)')
        print(f'未分类: {empty_root} ({empty_root/total*100:.1f}%)')
        
        # 显示TOP10词根
        print(f'\n=== TOP 10 词根 ===')
        top_roots = db.session.query(
            Word.root, db.func.count(Word.id).label('count')
        ).filter(Word.root != '').group_by(Word.root)\
         .order_by(db.desc('count')).limit(10).all()
        
        for root, count in top_roots:
            rd = WordRoot.query.filter_by(root=root).first()
            desc = rd.description if rd else ''
            print(f'  {root}: {count}个词 ({desc})')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='单词词根分类工具')
    parser.add_argument('--sync', action='store_true', help='同步词根库到数据库')
    parser.add_argument('--stats', action='store_true', help='显示统计信息')
    parser.add_argument('--mode', choices=['all', 'empty'], default='empty',
                        help='分类模式: all=所有未分类, empty=仅root为空的')
    args = parser.parse_args()
    
    if args.sync:
        sync_roots_to_db()
    elif args.stats:
        show_stats()
    else:
        print('=' * 50)
        print('单词词根批量分类工具')
        print('=' * 50)
        print(f'模式: {"所有未分类" if args.mode == "all" else "仅root为空"}')
        print('-' * 50)
        
        # 先同步词根库
        sync_roots_to_db()
        print()
        
        # 再分类单词
        classify_words(mode=args.mode)
        print()
        
        # 显示结果
        show_stats()
