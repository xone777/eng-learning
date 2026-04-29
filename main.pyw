"""
英语学习助手 - 打包启动入口
双击运行即可启动服务，自动打开浏览器
"""
import os
import sys
import webbrowser
import threading
import sqlite3

# 解决 PyInstaller 打包后的路径问题
def get_base_path():
    """获取程序运行的基础路径"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后的路径
        return sys._MEIPASS
    else:
        # 开发环境路径
        return os.path.dirname(os.path.abspath(__file__))


def get_data_path():
    """获取数据存储路径（与 exe 同级目录）"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))


def init_database():
    """初始化数据库（如果不存在）"""
    db_path = os.path.join(get_data_path(), 'learning.db')
    if not os.path.exists(db_path):
        print(f'数据库不存在，正在初始化: {db_path}')
        # 数据库会在 Flask app 启动时自动创建
    return db_path


def main():
    # 设置路径
    base_path = get_base_path()
    data_path = get_data_path()

    # 修改模板和静态文件路径
    os.environ['FLASK_BASE_PATH'] = base_path
    os.environ['FLASK_DATA_PATH'] = data_path

    # 初始化数据库
    db_path = init_database()

    # 导入 Flask 应用
    from app import create_app
    from models import db, User

    app = create_app(base_path=base_path, data_path=data_path)

    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='default').first():
            db.session.add(User(username='default', password_hash='default'))
            db.session.commit()

    host = '127.0.0.1'
    port = 5000
    url = f'http://{host}:{port}'

    # 1.5秒后自动打开浏览器
    def open_browser():
        import time
        time.sleep(1.5)
        webbrowser.open(url)

    threading.Thread(target=open_browser, daemon=True).start()

    print(f'英语学习助手已启动: {url}')
    print('关闭此窗口将停止服务')

    # 启动 Flask 服务
    app.run(debug=False, host=host, port=port, threaded=True)


if __name__ == '__main__':
    main()
