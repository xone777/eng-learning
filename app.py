"""英语学习助手 - Flask 应用主文件"""
import os
import json
import hashlib
import asyncio
import base64
from datetime import datetime

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
from flask_cors import CORS

from models import db, User, Word, WordRoot, QuizProgress, QuizHistory, ReadingHistory

# ---------- 应用工厂 ----------

def create_app(base_path=None, data_path=None):
    # 支持打包后的路径
    if base_path is None:
        base_path = os.path.dirname(os.path.abspath(__file__))
    if data_path is None:
        data_path = base_path

    template_dir = os.path.join(base_path, 'templates')
    static_dir = os.path.join(base_path, 'static')

    app = Flask(__name__,
                template_folder=template_dir,
                static_folder=static_dir)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(
        data_path, 'learning.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'eng-learning-secret-key-2025'

    CORS(app)
    db.init_app(app)

    # 注册蓝图
    from routes.words import words_bp
    from routes.quiz import quiz_bp
    from routes.reading import reading_bp
    from routes.tts import tts_bp
    from routes.settings import settings_bp

    app.register_blueprint(words_bp, url_prefix='/api/words')
    app.register_blueprint(quiz_bp, url_prefix='/api/quiz')
    app.register_blueprint(reading_bp, url_prefix='/api/reading')
    app.register_blueprint(tts_bp, url_prefix='/api/tts')
    app.register_blueprint(settings_bp, url_prefix='/api/settings')

    # 页面路由
    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/words')
    def words_page():
        return render_template('words.html')

    @app.route('/quiz')
    def quiz_page():
        return render_template('quiz.html')

    @app.route('/reading')
    def reading_page():
        return render_template('reading.html')

    @app.route('/settings')
    def settings_page():
        return render_template('settings.html')

    return app


# ---------- 启动入口 ----------

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='default').first():
            db.session.add(User(username='default', password_hash='default'))
            db.session.commit()
    print('🚀 英语学习助手已启动: http://127.0.0.1:5000')
    app.run(debug=False, host='127.0.0.1', port=5000, threaded=True)
