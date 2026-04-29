"""单词管理路由"""
import csv
import io
import re
from flask import Blueprint, request, jsonify
from models import db, Word, WordRoot

words_bp = Blueprint('words', __name__)


@words_bp.route('/', methods=['GET'])
def list_words():
    """获取单词列表，支持分页和搜索"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '')
    root_filter = request.args.get('root', '')

    query = Word.query
    if search:
        query = query.filter(
            db.or_(Word.word.contains(search), Word.translation.contains(search))
        )
    if root_filter:
        query = query.filter(Word.root == root_filter)

    pagination = query.order_by(Word.id).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'words': [{
            'id': w.id,
            'word': w.word,
            'prefix': w.prefix,
            'root': w.root,
            'suffix': w.suffix,
            'translation': w.translation,
            'phonetic': w.phonetic,
            'example': w.example,
            'example_translation': w.example_translation,
        } for w in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages,
    })


@words_bp.route('/<int:word_id>', methods=['GET'])
def get_word(word_id):
    """获取单个单词详情"""
    w = Word.query.get_or_404(word_id)
    return jsonify({
        'id': w.id,
        'word': w.word,
        'prefix': w.prefix,
        'root': w.root,
        'suffix': w.suffix,
        'translation': w.translation,
        'phonetic': w.phonetic,
        'example': w.example,
        'example_translation': w.example_translation,
    })


@words_bp.route('/', methods=['POST'])
def add_word():
    """添加单个单词"""
    data = request.get_json()
    word = data.get('word', '').strip().lower()
    if not word:
        return jsonify({'error': '单词不能为空'}), 400

    existing = Word.query.filter_by(word=word).first()
    if existing:
        return jsonify({'error': f'单词 {word} 已存在'}), 409

    # 自动拆分词根结构
    prefix, root, suffix = auto_split_word(word)

    new_word = Word(
        word=word,
        prefix=data.get('prefix', prefix),
        root=data.get('root', root),
        suffix=data.get('suffix', suffix),
        translation=data.get('translation', ''),
        phonetic=data.get('phonetic', ''),
        example=data.get('example', ''),
        example_translation=data.get('example_translation', ''),
    )
    db.session.add(new_word)
    db.session.commit()
    return jsonify({'message': '添加成功', 'id': new_word.id}), 201


@words_bp.route('/<int:word_id>', methods=['PUT'])
def update_word(word_id):
    """更新单词"""
    w = Word.query.get_or_404(word_id)
    data = request.get_json()
    for field in ['word', 'prefix', 'root', 'suffix', 'translation', 'phonetic', 'example', 'example_translation']:
        if field in data:
            setattr(w, field, data[field])
    db.session.commit()
    return jsonify({'message': '更新成功'})


@words_bp.route('/<int:word_id>', methods=['DELETE'])
def delete_word(word_id):
    """删除单词"""
    w = Word.query.get_or_404(word_id)
    db.session.delete(w)
    db.session.commit()
    return jsonify({'message': '删除成功'})


@words_bp.route('/import', methods=['POST'])
def import_words():
    """批量导入单词 - 支持 CSV/TXT"""
    file = request.files.get('file')
    if not file:
        return jsonify({'error': '请上传文件'}), 400

    filename = file.filename.lower()
    content = file.read().decode('utf-8')

    imported = 0
    skipped = 0

    try:
        if filename.endswith('.csv'):
            reader = csv.reader(io.StringIO(content))
            for row in reader:
                if len(row) < 2:
                    continue
                word = row[0].strip().lower()
                translation = row[1].strip() if len(row) > 1 else ''
                if not word:
                    continue
                existing = Word.query.filter_by(word=word).first()
                if existing:
                    skipped += 1
                    continue
                prefix, root, suffix = auto_split_word(word)
                phonetic = row[2].strip() if len(row) > 2 else ''
                example = row[3].strip() if len(row) > 3 else ''
                ex_trans = row[4].strip() if len(row) > 4 else ''
                db.session.add(Word(
                    word=word, prefix=prefix, root=root, suffix=suffix,
                    translation=translation, phonetic=phonetic,
                    example=example, example_translation=ex_trans
                ))
                imported += 1
        else:  # TXT 格式：每行 word,translation
            for line in content.strip().split('\n'):
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split(',')]
                word = parts[0].lower()
                translation = parts[1] if len(parts) > 1 else ''
                if not word:
                    continue
                existing = Word.query.filter_by(word=word).first()
                if existing:
                    skipped += 1
                    continue
                prefix, root, suffix = auto_split_word(word)
                db.session.add(Word(
                    word=word, prefix=prefix, root=root, suffix=suffix,
                    translation=translation
                ))
                imported += 1

        db.session.commit()
        return jsonify({'message': f'导入完成', 'imported': imported, 'skipped': skipped})

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'导入失败: {str(e)}'}), 500


@words_bp.route('/roots', methods=['GET'])
def list_roots():
    """获取所有词根及其关联的单词数量"""
    roots = db.session.query(
        Word.root, db.func.count(Word.id).label('word_count')
    ).filter(Word.root != '').group_by(Word.root).all()

    root_details = []
    for root, count in roots:
        rd = WordRoot.query.filter_by(root=root).first()
        root_details.append({
            'root': root,
            'description': rd.description if rd else '',
            'word_count': count,
        })

    return jsonify(root_details)


@words_bp.route('/roots/<root>', methods=['GET'])
def get_root_words(root):
    """获取指定词根下的所有单词"""
    words = Word.query.filter(Word.root == root).all()
    return jsonify([{
        'id': w.id,
        'word': w.word,
        'prefix': w.prefix,
        'root': w.root,
        'suffix': w.suffix,
        'translation': w.translation,
        'phonetic': w.phonetic,
        'example': w.example,
        'example_translation': w.example_translation,
    } for w in words])


@words_bp.route('/split', methods=['POST'])
def split_word():
    """手动拆分单词结构"""
    data = request.get_json()
    word_id = data.get('word_id')
    if word_id:
        w = Word.query.get_or_404(word_id)
        w.prefix = data.get('prefix', w.prefix)
        w.root = data.get('root', w.root)
        w.suffix = data.get('suffix', w.suffix)
        db.session.commit()
        return jsonify({'message': '拆分已保存'})
    return jsonify({'error': '缺少 word_id'}), 400


def auto_split_word(word):
    """自动拆分单词为前缀、词根、后缀"""
    # 常见前缀
    prefixes = ['un', 're', 'in', 'im', 'dis', 'pre', 'post', 'over', 'under',
                'out', 'sub', 'super', 'inter', 'trans', 'anti', 'auto', 'co',
                'counter', 'de', 'ex', 'fore', 'mid', 'mis', 'non', 'semi',
                'pro', 'tele', 'mini', 'macro', 'micro', 'multi', 'bi', 'tri']

    # 常见后缀
    suffixes = ['tion', 'sion', 'ment', 'ness', 'able', 'ible', 'ful', 'less',
                'ous', 'ive', 'al', 'ial', 'ent', 'ant', 'ary', 'ery', 'ory',
                'ing', 'ed', 'er', 'est', 'ly', 'ity', 'ence', 'ance', 'ure',
                'ate', 'ize', 'ise', 'fy', 'en', 'dom', 'ship', 'ism', 'ist']

    prefix = ''
    root = word
    suffix = ''

    # 匹配前缀
    for p in sorted(prefixes, key=len, reverse=True):
        if word.startswith(p) and len(word) > len(p) + 2:
            prefix = p
            root = word[len(p):]
            break

    # 匹配后缀
    for s in sorted(suffixes, key=len, reverse=True):
        if root.endswith(s) and len(root) > len(s) + 1:
            suffix = s
            root = root[:-len(s)]
            break

    # 尝试匹配已知词根
    known_root = WordRoot.query.filter(WordRoot.root == root).first()
    if known_root:
        pass  # root 已匹配

    return prefix, root, suffix
