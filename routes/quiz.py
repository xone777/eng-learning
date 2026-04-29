"""单词选择题路由"""
import random
from flask import Blueprint, request, jsonify
from models import db, Word, QuizProgress, QuizHistory

quiz_bp = Blueprint('quiz', __name__)


@quiz_bp.route('/start', methods=['POST'])
def start_quiz():
    """开始新一轮答题"""
    data = request.get_json() or {}
    level_count = data.get('level_count', 10)  # 每轮关卡数

    # 用 with_entities 一次性加载所有必要字段（避免 N+1 lazy load）
    cols = (Word.id, Word.word, Word.translation, Word.phonetic,
            Word.example, Word.example_translation, Word.root)
    all_rows = Word.query.with_entities(*cols).all()
    if len(all_rows) < 4:
        return jsonify({'error': '单词库至少需要4个单词才能开始答题'}), 400

    # 随机选题
    quiz_words = random.sample(all_rows, min(level_count, len(all_rows)))

    # 清除当前进行中的进度
    QuizProgress.query.filter_by(status='active').update({'status': 'abandoned'})

    # 创建新进度
    progress = QuizProgress(
        quiz_type='word_choice',
        current_index=0,
        total=len(quiz_words),
        correct_count=0,
        level_count=level_count,
        status='active',
    )
    db.session.add(progress)
    db.session.commit()

    # 预计算：词根分组 (root -> [row, ...]) 避免每题重复遍历
    root_groups = {}
    for row in all_rows:
        key = row[6] or ''  # root 在第7列
        root_groups.setdefault(key, []).append(row)

    # 预计算：所有 word_id 集合 + 所有词列表（用于 O(1) 排除和干扰项补充）
    all_ids = {row[0] for row in all_rows}  # id 在第1列
    all_words_list = all_rows  # 所有词列表，用于补充干扰项

    # 构造题目
    questions = []
    for i, wrow in enumerate(quiz_words):
        # wrow: (id, word, translation, phonetic, example, example_translation, root)
        options = _generate_options_fast_row(wrow, root_groups, all_ids, all_words_list)
        questions.append({
            'index': i,
            'word_id': wrow[0],
            'word': wrow[1],
            'translation': wrow[2],
            'phonetic': wrow[3],
            'example': wrow[4],
            'example_translation': wrow[5],
            'options': options,
        })

    return jsonify({
        'progress_id': progress.id,
        'total': len(questions),
        'questions': questions,
    })


@quiz_bp.route('/answer', methods=['POST'])
def submit_answer():
    """提交答案"""
    data = request.get_json()
    progress_id = data.get('progress_id')
    question_index = data.get('question_index')
    selected_word_id = data.get('selected_word_id')

    progress = QuizProgress.query.get_or_404(progress_id)
    if progress.status != 'active':
        return jsonify({'error': '该答题进度已结束'}), 400

    # 重新生成题目列表（使用相同随机种子或存储）
    # 为了简化，我们从 progress 中获取信息
    # 这里使用简化的方式：记录正确/错误
    correct_word_id = data.get('correct_word_id')
    is_correct = selected_word_id == correct_word_id

    if is_correct:
        progress.correct_count += 1
    else:
        wrong_words = progress.get_wrong_words()
        wrong_words.append({
            'question_index': question_index,
            'selected': selected_word_id,
            'correct': correct_word_id,
        })
        progress.set_wrong_words(wrong_words)

    progress.current_index = question_index + 1

    # 检查是否完成
    if progress.current_index >= progress.total:
        progress.status = 'completed'
        # 保存到历史记录
        accuracy = round(progress.correct_count / progress.total * 100, 1) if progress.total > 0 else 0
        history = QuizHistory(
            total=progress.total,
            correct=progress.correct_count,
            accuracy_rate=accuracy,
        )
        db.session.add(history)

    db.session.commit()

    return jsonify({
        'is_correct': is_correct,
        'current_index': progress.current_index,
        'total': progress.total,
        'correct_count': progress.correct_count,
        'status': progress.status,
    })


@quiz_bp.route('/progress', methods=['GET'])
def get_progress():
    """获取当前答题进度"""
    progress = QuizProgress.query.filter_by(status='active').first()
    if not progress:
        return jsonify({'active': False})

    return jsonify({
        'active': True,
        'progress_id': progress.id,
        'current_index': progress.current_index,
        'total': progress.total,
        'correct_count': progress.correct_count,
        'level_count': progress.level_count,
    })


@quiz_bp.route('/save', methods=['POST'])
def save_progress():
    """保存进度并退出"""
    data = request.get_json()
    progress_id = data.get('progress_id')
    if progress_id:
        progress = QuizProgress.query.get(progress_id)
        if progress and progress.status == 'active':
            progress.status = 'saved'
            db.session.commit()
    return jsonify({'message': '进度已保存'})


@quiz_bp.route('/history', methods=['GET'])
def quiz_history():
    """获取答题历史"""
    histories = QuizHistory.query.order_by(QuizHistory.date.desc()).limit(50).all()
    return jsonify([{
        'id': h.id,
        'date': h.date.strftime('%Y-%m-%d %H:%M'),
        'total': h.total,
        'correct': h.correct,
        'accuracy_rate': h.accuracy_rate,
    } for h in histories])


def _generate_options_fast_row(correct_row, root_groups, all_ids, all_words_list):
    """生成选择题选项（优化版：使用预计算数据 + 元组行，确保固定4个选项）"""
    # correct_row: (id, word, translation, phonetic, example, example_translation, root)
    cid, cword, ctrans, _, _, _, croot = correct_row

    # 同词根词：从预计算的分组中取（排除自身）
    root_key = croot or ''
    same_root = [w for w in root_groups.get(root_key, []) if w[0] != cid]
    random.shuffle(same_root)

    # 其他词：利用 all_ids 集合快速排除，从所有词中找
    same_root_ids = {w[0] for w in same_root}
    other_words = [w for w in all_words_list
                   if w[0] != cid and w[0] not in same_root_ids]
    random.shuffle(other_words)

    # 确保有足够的干扰项：same_root 优先，再从 other_words 补充
    available = same_root + other_words
    distractors = []
    seen_ids = {cid}

    for w in available:
        if len(distractors) >= 3:
            break
        if w[0] not in seen_ids:
            distractors.append(w)
            seen_ids.add(w[0])

    # 凑满3个干扰项（如果还不够，从所有词中强制补充）
    while len(distractors) < 3:
        found = False
        for row in all_words_list:
            if row[0] not in seen_ids:
                distractors.append(row)
                seen_ids.add(row[0])
                found = True
                if len(distractors) >= 3:
                    break
        if not found:
            break

    # 构造选项：1个正确答案 + 3个干扰项 = 4个
    options = [{
        'word_id': cid,
        'word': cword,
        'translation': ctrans,
        'is_correct': True,
    }]
    for w in distractors[:3]:
        options.append({
            'word_id': w[0],
            'word': w[1],
            'translation': w[2],
            'is_correct': False,
        })

    random.shuffle(options)
    # 确保恰好4个选项
    return options[:4]
