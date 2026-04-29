"""数据库初始化脚本"""
from app import create_app
from models import db, User, Word, WordRoot

# 常见词根数据
COMMON_ROOTS = [
    ('spect', '看，观察'),
    ('dict', '说，讲'),
    ('port', '搬运，带'),
    ('duct', '引导，带领'),
    ('ject', '投掷，扔'),
    ('tract', '拉，拖'),
    ('struct', '建造，构建'),
    ('gress', '步，走'),
    ('mitt', '发送，投'),
    ('cept', '拿，抓'),
    ('cred', '相信，信任'),
    ('cur', '跑，流动'),
    ('flect', '弯曲'),
    ('frag', '打碎，破'),
    ('gen', '出生，产生'),
    ('graph', '写，画'),
    ('ject', '投，掷'),
    ('lect', '选择，收集'),
    ('mand', '命令，要求'),
    ('min', '小，少'),
    ('mit', '发送，放出'),
    ('mov', '移动'),
    ('pend', '悬挂'),
    ('pop', '人民'),
    ('rupt', '打破，断'),
    ('scrib', '写'),
    ('sequ', '跟随'),
    ('sist', '站立'),
    ('spec', '看'),
    ('tain', '保持，握住'),
    ('tend', '伸展'),
    ('tract', '拉，拖'),
    ('ven', '来'),
    ('vert', '转'),
    ('vid', '看'),
    ('viv', '活'),
    ('voc', '声音，叫喊'),
]

# 示例单词数据
SAMPLE_WORDS = [
    ('inspect', 'in', 'spect', '', '检查，视察', '/ɪnˈspekt/', 'The inspector will inspect the building.', '检查员将检查这栋建筑。'),
    ('respect', 're', 'spect', '', '尊重，尊敬', '/rɪˈspekt/', 'We should respect our elders.', '我们应该尊敬长辈。'),
    ('predict', 'pre', 'dict', '', '预测，预言', '/prɪˈdɪkt/', 'It is difficult to predict the weather.', '很难预测天气。'),
    ('dictate', '', 'dict', 'ate', '口述，命令', '/dɪkˈteɪt/', 'The boss will dictate the letter.', '老板将口述这封信。'),
    ('transport', 'trans', 'port', '', '运输，运送', '/trænsˈpɔːrt/', 'We transport goods by truck.', '我们用卡车运输货物。'),
    ('export', 'ex', 'port', '', '出口，输出', '/ɪkˈspɔːrt/', 'China exports many products.', '中国出口许多产品。'),
    ('conduct', 'con', 'duct', '', '指挥，引导', '/kənˈdʌkt/', 'He will conduct the orchestra.', '他将指挥管弦乐队。'),
    ('product', 'pro', 'duct', '', '产品，产物', '/ˈprɒdʌkt/', 'This is a high-quality product.', '这是一个高质量的产品。'),
    ('inject', 'in', 'ject', '', '注射，注入', '/ɪnˈdʒekt/', 'The nurse will inject the medicine.', '护士将注射药物。'),
    ('project', 'pro', 'ject', '', '项目，计划', '/ˈprɒdʒekt/', 'The project is on schedule.', '项目按计划进行。'),
    ('attract', 'at', 'tract', '', '吸引', '/əˈtrækt/', 'The magnet attracts iron.', '磁铁吸引铁。'),
    ('distract', 'dis', 'tract', '', '分散注意力', '/dɪˈstrækt/', 'The noise will distract me.', '噪音会分散我的注意力。'),
    ('construct', 'con', 'struct', '', '建造，构建', '/kənˈstrʌkt/', 'They will construct a new bridge.', '他们将建造一座新桥。'),
    ('structure', '', 'struct', 'ure', '结构，构造', '/ˈstrʌktʃər/', 'The structure of the building is strong.', '建筑的结构很坚固。'),
    ('progress', 'pro', 'gress', '', '进步，进展', '/ˈprɒɡres/', 'She made good progress in English.', '她在英语方面取得了很大进步。'),
    ('accept', 'ac', 'cept', '', '接受', '/əkˈsept/', 'Please accept my apology.', '请接受我的道歉。'),
    ('concept', 'con', 'cept', '', '概念，观念', '/ˈkɒnsept/', 'This is a difficult concept to understand.', '这是一个难以理解的概念。'),
    ('credit', 'cred', 'it', '', '信用，信任', '/ˈkredɪt/', 'She has good credit.', '她有良好的信用。'),
    ('incredible', 'in', 'cred', 'ible', '难以置信的', '/ɪnˈkredəbl/', 'The story is incredible.', '这个故事令人难以置信。'),
    ('fragment', 'frag', 'ment', '', '碎片，片段', '/ˈfræɡmənt/', 'Only a fragment of the vase survived.', '只有花瓶的碎片留存下来。'),
    ('generate', 'gen', 'er', 'ate', '产生，生成', '/ˈdʒenəreɪt/', 'The machine generates electricity.', '这台机器发电。'),
    ('autograph', 'auto', 'graph', '', '亲笔签名', '/ˈɔːtəɡræf/', 'I got his autograph.', '我得到了他的亲笔签名。'),
    ('telegraph', 'tele', 'graph', '', '电报', '/ˈtelɪɡræf/', 'They sent a telegraph message.', '他们发了一封电报。'),
    ('select', 'se', 'lect', '', '选择，挑选', '/sɪˈlekt/', 'Please select one option.', '请选择一个选项。'),
    ('collect', 'col', 'lect', '', '收集，聚集', '/kəˈlekt/', 'He collects stamps.', '他收集邮票。'),
    ('command', 'com', 'mand', '', '命令，指挥', '/kəˈmɑːnd/', 'The general gave the command.', '将军下达了命令。'),
    ('demand', 'de', 'mand', '', '要求，需求', '/dɪˈmɑːnd/', 'The demand for oil is high.', '对石油的需求很高。'),
    ('minimum', 'min', 'im', 'um', '最小值，最低限度', '/ˈmɪnɪməm/', 'The minimum age is 18.', '最低年龄限制是18岁。'),
    ('minister', 'min', 'ist', 'er', '部长，牧师', '/ˈmɪnɪstər/', 'The minister gave a speech.', '部长发表了演讲。'),
    ('transmit', 'trans', 'mit', '', '传输，传播', '/trænzˈmɪt/', 'The signal is transmitted by radio.', '信号通过无线电传输。'),
    ('permit', 'per', 'mit', '', '允许，许可', '/pərˈmɪt/', 'Do you permit me to leave?', '你允许我离开吗？'),
    ('movement', 'move', 'ment', '', '运动，移动', '/ˈmuːvmənt/', 'The movement of the planets is predictable.', '行星的运动是可以预测的。'),
    ('suspend', 'sus', 'pend', '', '暂停，悬挂', '/səˈspend/', 'The project was suspended.', '项目被暂停了。'),
    ('popular', 'popul', 'ar', '', '流行的，受欢迎的', '/ˈpɒpjələr/', 'This song is very popular.', '这首歌很受欢迎。'),
    ('interrupt', 'inter', 'rupt', '', '打断，中断', '/ˌɪntəˈrʌpt/', 'Please don\'t interrupt me.', '请不要打断我。'),
    ('describe', 'de', 'scrib', 'e', '描述，描写', '/dɪˈskraɪb/', 'Can you describe the picture?', '你能描述这幅画吗？'),
    ('sequence', 'sequ', 'ence', '', '顺序，序列', '/ˈsiːkwəns/', 'The events happened in sequence.', '事件按顺序发生。'),
    ('assist', 'as', 'sist', '', '帮助，协助', '/əˈsɪst/', 'I will assist you with the task.', '我将协助你完成这项任务。'),
    ('maintain', 'main', 'tain', '', '维持，保持', '/meɪnˈteɪn/', 'We must maintain the equipment.', '我们必须维护设备。'),
    ('extend', 'ex', 'tend', '', '延伸，扩展', '/ɪkˈstend/', 'We will extend the deadline.', '我们将延长截止日期。'),
    ('convene', 'con', 'ven', 'e', '召集，集合', '/kənˈviːn/', 'The committee will convene tomorrow.', '委员会明天将召开会议。'),
    ('convert', 'con', 'vert', '', '转换，改变', '/kənˈvɜːrt/', 'We can convert water to ice.', '我们可以把水变成冰。'),
    ('evident', 'e', 'vid', 'ent', '明显的，明白的', '/ˈevɪdənt/', 'It is evident that he is wrong.', '很明显他错了。'),
    ('revive', 're', 'viv', 'e', '复活，复苏', '/rɪˈvaɪv/', 'The economy is beginning to revive.', '经济开始复苏。'),
    ('advocate', 'ad', 'voc', 'ate', '提倡，主张', '/ˈædvəkeɪt/', 'She advocates for human rights.', '她倡导人权。'),
]


def seed_data():
    """填充初始数据"""
    app = create_app()
    with app.app_context():
        db.create_all()

        # 创建默认用户
        if not User.query.filter_by(username='default').first():
            user = User(username='default', password_hash='default')
            db.session.add(user)
            print('[OK] 默认用户已创建')

        # 导入词根数据
        for root, desc in COMMON_ROOTS:
            existing = WordRoot.query.filter_by(root=root).first()
            if not existing:
                db.session.add(WordRoot(root=root, description=desc))
        db.session.commit()
        print(f'[OK] 词根数据已导入 ({len(COMMON_ROOTS)} 条)')

        # 导入示例单词
        for word, prefix, root, suffix, trans, phonetic, example, ex_trans in SAMPLE_WORDS:
            existing = Word.query.filter_by(word=word).first()
            if not existing:
                db.session.add(Word(
                    word=word, prefix=prefix, root=root, suffix=suffix,
                    translation=trans, phonetic=phonetic,
                    example=example, example_translation=ex_trans
                ))
        db.session.commit()
        print(f'[OK] 示例单词已导入 ({len(SAMPLE_WORDS)} 条)')

        print('\n数据库初始化完成！运行 python app.py 启动服务。')


if __name__ == '__main__':
    seed_data()
