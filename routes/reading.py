"""阅读理解路由"""
import json
from flask import Blueprint, request, jsonify
from models import db, ReadingHistory, User

reading_bp = Blueprint('reading', __name__)


@reading_bp.route('/generate', methods=['POST'])
def generate_reading():
    """AI 生成阅读理解短文与题目"""
    data = request.get_json() or {}
    difficulty = data.get('difficulty', 'medium')
    word_limit = data.get('word_limit', 200)
    topic = data.get('topic', '')

    # 获取用户设置的 API Key
    user = User.query.filter_by(username='default').first()
    settings = user.get_settings() if user else {}
    api_key = settings.get('openai_api_key', '')
    api_base = settings.get('openai_api_base', 'https://api.openai.com/v1')
    model = settings.get('openai_model', 'gpt-3.5-turbo')

    if not api_key:
        return jsonify({'error': '请先在设置页面配置 OpenAI API Key'}), 400

    # 构造 prompt
    difficulty_map = {
        'easy': '初级（CEFR A1-A2），使用简单词汇和短句',
        'medium': '中级（CEFR B1-B2），使用中等词汇和复合句',
        'hard': '高级（CEFR C1-C2），使用高级词汇和复杂句式',
    }

    diff_desc = difficulty_map.get(difficulty, difficulty_map['medium'])

    prompt = f"""请生成一篇英语阅读理解短文及配套题目。要求如下：

1. 短文字数：{word_limit} 词左右
2. 难度级别：{diff_desc}
{'3. 主题：' + topic if topic else '3. 主题：自由选择，推荐科技、文化、自然等有趣话题'}

请严格按照以下 JSON 格式输出，不要添加任何其他文本：

{{
    "title": "短文标题",
    "passage": "短文正文（英文）",
    "passage_translation": "短文中文翻译",
    "questions": [
        {{
            "id": 1,
            "question": "题目内容（英文）",
            "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
            "correct_answer": "A",
            "explanation": "答案解析（中英文均可）"
        }}
    ]
}}

请生成 3-5 道阅读理解题，包含细节理解题、推理判断题和主旨大意题。"""

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=api_base)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {'role': 'system', 'content': 'You are an English learning content creator. Always respond with valid JSON only.'},
                {'role': 'user', 'content': prompt},
            ],
            temperature=0.8,
            max_tokens=2000,
        )

        content = response.choices[0].message.content.strip()
        # 尝试提取 JSON
        if content.startswith('```'):
            content = content.split('```')[1]
            if content.startswith('json'):
                content = content[4:]

        result = json.loads(content)

        # 保存到数据库
        record = ReadingHistory(
            title=result.get('title', ''),
            passage=result.get('passage', ''),
            passage_translation=result.get('passage_translation', ''),
            questions=json.dumps(result.get('questions', []), ensure_ascii=False),
            difficulty=difficulty,
            word_limit=word_limit,
        )
        db.session.add(record)
        db.session.commit()

        return jsonify({
            'id': record.id,
            'title': result.get('title', ''),
            'passage': result.get('passage', ''),
            'passage_translation': result.get('passage_translation', ''),
            'questions': result.get('questions', []),
        })

    except json.JSONDecodeError:
        return jsonify({'error': 'AI 返回内容格式错误，请重试'}), 500
    except Exception as e:
        return jsonify({'error': f'生成失败: {str(e)}'}), 500


@reading_bp.route('/submit', methods=['POST'])
def submit_reading():
    """提交阅读理解答案，AI 评测"""
    data = request.get_json()
    record_id = data.get('id')
    user_answers = data.get('answers', {})

    record = ReadingHistory.query.get_or_404(record_id)
    questions = record.get_questions()

    # 本地评分
    correct_count = 0
    results = []
    for q in questions:
        qid = str(q.get('id', ''))
        user_ans = user_answers.get(qid, '')
        correct = q.get('correct_answer', '')
        is_correct = user_ans.upper() == correct.upper()
        if is_correct:
            correct_count += 1
        results.append({
            'question_id': qid,
            'user_answer': user_ans,
            'correct_answer': correct,
            'is_correct': is_correct,
            'explanation': q.get('explanation', ''),
        })

    accuracy = round(correct_count / len(questions) * 100, 1) if questions else 0

    # 保存用户答案
    record.set_user_answers(user_answers)

    # AI 详细反馈（如果配置了 API）
    ai_feedback = ''
    user = User.query.filter_by(username='default').first()
    settings = user.get_settings() if user else {}
    api_key = settings.get('openai_api_key', '')

    if api_key:
        try:
            from openai import OpenAI
            api_base = settings.get('openai_api_base', 'https://api.openai.com/v1')
            model = settings.get('openai_model', 'gpt-3.5-turbo')

            feedback_prompt = f"""请对以下阅读理解答案进行详细点评和教学反馈：

短文：{record.passage[:500]}

题目和答案：
{json.dumps(results, ensure_ascii=False, indent=2)}

正确率：{accuracy}%

请提供：
1. 总体评价
2. 每道错题的具体解析
3. 学习建议"""

            client = OpenAI(api_key=api_key, base_url=api_base)
            fb_response = client.chat.completions.create(
                model=model,
                messages=[
                    {'role': 'system', 'content': 'You are an English teacher. Provide detailed feedback in Chinese.'},
                    {'role': 'user', 'content': feedback_prompt},
                ],
                temperature=0.7,
                max_tokens=1500,
            )
            ai_feedback = fb_response.choices[0].message.content.strip()
        except Exception:
            ai_feedback = 'AI 反馈生成失败，请稍后重试。'

    record.ai_feedback = ai_feedback
    db.session.commit()

    return jsonify({
        'results': results,
        'accuracy': accuracy,
        'correct_count': correct_count,
        'total_questions': len(questions),
        'ai_feedback': ai_feedback,
    })


@reading_bp.route('/history', methods=['GET'])
def reading_history():
    """获取阅读理解历史"""
    records = ReadingHistory.query.order_by(ReadingHistory.created_at.desc()).limit(50).all()
    return jsonify([{
        'id': r.id,
        'passage_preview': r.passage[:100] + '...' if len(r.passage) > 100 else r.passage,
        'difficulty': r.difficulty,
        'word_limit': r.word_limit,
        'has_answers': bool(r.user_answers and r.user_answers != '[]'),
        'created_at': r.created_at.strftime('%Y-%m-%d %H:%M'),
    } for r in records])


@reading_bp.route('/<int:record_id>', methods=['GET'])
def get_reading(record_id):
    """获取单条阅读理解记录"""
    r = ReadingHistory.query.get_or_404(record_id)
    return jsonify({
        'id': r.id,
        'title': r.title or '',
        'passage': r.passage,
        'passage_translation': r.passage_translation or '',
        'questions': r.get_questions(),
        'user_answers': r.get_user_answers(),
        'ai_feedback': r.ai_feedback,
        'difficulty': r.difficulty,
        'word_limit': r.word_limit,
        'created_at': r.created_at.strftime('%Y-%m-%d %H:%M'),
    })
