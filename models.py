"""数据库模型定义 - 英语学习助手"""
import json
from datetime import datetime
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    """用户表"""
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    settings = db.Column(db.Text, default='{}')  # JSON 格式设置
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_settings(self):
        return json.loads(self.settings) if self.settings else {}

    def set_settings(self, settings_dict):
        self.settings = json.dumps(settings_dict, ensure_ascii=False)


class Word(db.Model):
    """单词表"""
    __tablename__ = 'words'
    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), unique=True, nullable=False, index=True)
    prefix = db.Column(db.String(50), default='')
    root = db.Column(db.String(50), default='', index=True)
    suffix = db.Column(db.String(50), default='')
    translation = db.Column(db.String(500), default='')
    phonetic = db.Column(db.String(100), default='')  # 音标
    example = db.Column(db.String(500), default='')  # 例句
    example_translation = db.Column(db.String(500), default='')  # 例句翻译
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class WordRoot(db.Model):
    """词根字典表"""
    __tablename__ = 'word_roots'
    id = db.Column(db.Integer, primary_key=True)
    root = db.Column(db.String(50), unique=True, nullable=False, index=True)
    description = db.Column(db.String(500), default='')


class QuizProgress(db.Model):
    """答题进度表"""
    __tablename__ = 'quiz_progress'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), default=1)
    quiz_type = db.Column(db.String(20), default='word_choice')  # 题目类型
    current_index = db.Column(db.Integer, default=0)  # 当前题号
    total = db.Column(db.Integer, default=0)  # 总题数
    correct_count = db.Column(db.Integer, default=0)  # 正确数
    wrong_words = db.Column(db.Text, default='[]')  # 错题列表 JSON
    status = db.Column(db.String(20), default='active')  # active/completed
    level_count = db.Column(db.Integer, default=10)  # 每轮关卡数
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def get_wrong_words(self):
        return json.loads(self.wrong_words) if self.wrong_words else []

    def set_wrong_words(self, words_list):
        self.wrong_words = json.dumps(words_list, ensure_ascii=False)


class QuizHistory(db.Model):
    """答题历史记录表"""
    __tablename__ = 'quiz_history'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), default=1)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    total = db.Column(db.Integer, default=0)
    correct = db.Column(db.Integer, default=0)
    accuracy_rate = db.Column(db.Float, default=0.0)


class ReadingHistory(db.Model):
    """阅读理解记录表"""
    __tablename__ = 'reading_history'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), default=1)
    title = db.Column(db.String(200), default='')  # 短文标题
    passage = db.Column(db.Text, default='')  # 短文内容
    passage_translation = db.Column(db.Text, default='')  # 短文中文翻译
    questions = db.Column(db.Text, default='[]')  # 题目 JSON
    user_answers = db.Column(db.Text, default='[]')  # 用户答案 JSON
    ai_feedback = db.Column(db.Text, default='')  # AI 反馈
    difficulty = db.Column(db.String(20), default='medium')  # 难度
    word_limit = db.Column(db.Integer, default=200)  # 字数限制
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_questions(self):
        return json.loads(self.questions) if self.questions else []

    def set_questions(self, questions_list):
        self.questions = json.dumps(questions_list, ensure_ascii=False)

    def get_user_answers(self):
        return json.loads(self.user_answers) if self.user_answers else []

    def set_user_answers(self, answers_list):
        self.user_answers = json.dumps(answers_list, ensure_ascii=False)


def init_db(app):
    """初始化数据库"""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        # 创建默认用户（如果不存在）
        if not User.query.filter_by(username='default').first():
            default_user = User(username='default', password_hash='default', settings='{}')
            db.session.add(default_user)
            db.session.commit()
