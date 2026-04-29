"""设置路由"""
import os
import glob
from flask import Blueprint, request, jsonify
from models import db, User

settings_bp = Blueprint('settings', __name__)

AUDIO_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                'static', 'audio_cache')


@settings_bp.route('/', methods=['GET'])
def get_settings():
    user = User.query.filter_by(username='default').first()
    s = user.get_settings() if user else {}
    # 不返回 API Key 明文
    return jsonify({
        'openai_api_base': s.get('openai_api_base', ''),
        'openai_model': s.get('openai_model', 'gpt-3.5-turbo'),
        'has_api_key': bool(s.get('openai_api_key', '')),
        'tts_voice': s.get('tts_voice', 'en-US-AriaNeural'),
        'tts_rate': s.get('tts_rate', '+0%'),
    })


@settings_bp.route('/', methods=['POST'])
def save_settings():
    data = request.get_json() or {}
    user = User.query.filter_by(username='default').first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404

    s = user.get_settings()
    if data.get('openai_api_key'):
        s['openai_api_key'] = data['openai_api_key']
    if data.get('openai_api_base'):
        s['openai_api_base'] = data['openai_api_base']
    if data.get('openai_model'):
        s['openai_model'] = data['openai_model']
    if data.get('tts_voice'):
        s['tts_voice'] = data['tts_voice']
    if data.get('tts_rate'):
        s['tts_rate'] = data['tts_rate']

    user.set_settings(s)
    db.session.commit()
    return jsonify({'message': '设置已保存'})
