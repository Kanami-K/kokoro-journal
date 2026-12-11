# 最初の教えを登録するためのファイル。1回だけ実行する
# 使い方:ターミナルで  python seed.py
from app import app
from models import db, Teaching

# 最初の教え(グループごとに1つ)。message は自分のことばに書きかえてOK
SAMPLE_TEACHINGS = [
    {
        "name": "無常",
        "message": "変わらないものは、何ひとつない。今の不安も、ずっとは続かない。",
        "mood_group": "不安",
        "kind": "初期仏教",
        "source": "諸行無常(三法印)",
    },
    {
        "name": "二の矢",
        "message": "出来事は一の矢。思い返して自分を刺す二の矢は、受けなくていい。",
        "mood_group": "怒り",
        "kind": "初期仏教",
        "source": "相応部経典",
    },
    {
        "name": "慈しみ",
        "message": "すべての生きものの幸せを願う気持ちを、自分にも向けてよい。",
        "mood_group": "悲しみ",
        "kind": "初期仏教",
        "source": "慈経(スッタニパータ)",
    },
    {
        "name": "毒矢のたとえ",
        "message": "考えこむより先に、目の前のひとつから手をつける。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "中部経典",
    },
    {
        "name": "インドラの網",
        "message": "網の結び目の宝石のように、あなたも世界とつながり、映し合っている。",
        "mood_group": "おだやか",
        "kind": "大乗仏教",
        "source": "華厳経",
    },
]

with app.app_context():
    # すでに教えがあるときは、二重に登録しないように何もしない
    if Teaching.query.count() > 0:
        print("すでに教えが登録されているので、何もしませんでした。")
    else:
        for item in SAMPLE_TEACHINGS:
            db.session.add(Teaching(**item))   # **item は辞書の中身を name=..., message=... と渡す書き方
        db.session.commit()
        print(f"{len(SAMPLE_TEACHINGS)}つの教えを登録しました。")