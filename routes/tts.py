"""TTS 语音播放路由"""
import os
import hashlib
import asyncio
from flask import Blueprint, request, jsonify, send_file
from models import db, User

tts_bp = Blueprint('tts', __name__)

# 音频缓存目录
AUDIO_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                'static', 'audio_cache')
os.makedirs(AUDIO_CACHE_DIR, exist_ok=True)


@tts_bp.route('/', methods=['POST'])
def text_to_speech():
    """将文本转换为语音并返回音频文件"""
    data = request.get_json() or {}
    text = data.get('text', '').strip()
    voice = data.get('voice', 'en-US-AriaNeural')  # 默认美音女声
    rate = data.get('rate', '+0%')  # 语速

    if not text:
        return jsonify({'error': '文本不能为空'}), 400

    # 生成缓存文件名
    cache_key = hashlib.md5(f'{text}_{voice}_{rate}'.encode()).hexdigest()
    cache_path = os.path.join(AUDIO_CACHE_DIR, f'{cache_key}.mp3')

    # 检查缓存
    if os.path.exists(cache_path):
        return jsonify({'audio_url': f'/static/audio_cache/{cache_key}.mp3'})

    # 使用 edge-tts 生成语音
    try:
        async def generate():
            import edge_tts
            communicate = edge_tts.Communicate(text, voice, rate=rate)
            await communicate.save(cache_path)

        # 运行异步任务
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(generate())
        loop.close()

        return jsonify({'audio_url': f'/static/audio_cache/{cache_key}.mp3'})

    except Exception as e:
        return jsonify({'error': f'语音生成失败: {str(e)}'}), 500


@tts_bp.route('/clear-cache', methods=['POST'])
def clear_cache():
    """清除所有语音缓存"""
    import glob
    files = glob.glob(os.path.join(AUDIO_CACHE_DIR, '*.mp3'))
    for f in files:
        try:
            os.remove(f)
        except Exception:
            pass
    return jsonify({'message': f'已清除 {len(files)} 个缓存文件'})


@tts_bp.route('/voices', methods=['GET'])
def list_voices():
    """获取可用的语音列表"""
    voices = [
        {'id': 'en-US-AriaNeural', 'name': 'Aria (美音女声)', 'lang': 'en-US', 'gender': 'Female'},
        {'id': 'en-US-DavisNeural', 'name': 'Davis (美音男声)', 'lang': 'en-US', 'gender': 'Male'},
        {'id': 'en-US-JennyNeural', 'name': 'Jenny (美音女声)', 'lang': 'en-US', 'gender': 'Female'},
        {'id': 'en-US-GuyNeural', 'name': 'Guy (美音男声)', 'lang': 'en-US', 'gender': 'Male'},
        {'id': 'en-GB-SoniaNeural', 'name': 'Sonia (英音女声)', 'lang': 'en-GB', 'gender': 'Female'},
        {'id': 'en-GB-RyanNeural', 'name': 'Ryan (英音男声)', 'lang': 'en-GB', 'gender': 'Male'},
        {'id': 'en-AU-NatashaNeural', 'name': 'Natasha (澳音女声)', 'lang': 'en-AU', 'gender': 'Female'},
    ]
    return jsonify(voices)
