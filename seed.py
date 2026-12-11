# 大事な教えをまとめておくファイル(教えの「原本」)
# データベースはGitHubに上げないので、ここに書いておけば、どのPCでも同じ教えを入れられる
#
# 使い方:ターミナルで  python seed.py
# - まだデータベースに入っていない名前の教えだけを足す(何度実行しても二重にならない)
# - すでに入っている教えで、読みがなが空のものには、ここの読みがなを入れる
# - すでに入っている教えのことばを、ここで書きかえても、データベースの方は変わらない
#   (登録済みの教えを直すのは「編集」の画面で行う。直したら、ここも同じように直しておく)
from app import app
from models import db, Teaching

SAMPLE_TEACHINGS = [
    # ===== 不安 =====
    {
        "name": "無常",
        "reading": "むじょう",
        "message": "変わらないものは、何ひとつない。今の不安も、ずっとは続かない。",
        "mood_group": "不安",
        "kind": "初期仏教",
        "source": "諸行無常(三法印)",
    },
    {
        "name": "一夜賢者の偈",
        "reading": "いちやけんじゃのげ",
        "message": "過ぎたことを追わず、まだ来ないことを思いわずらわない。今日、この時を生きればいい。",
        "mood_group": "不安",
        "kind": "初期仏教",
        "source": "中部経典",
    },
    {
        "name": "空",
        "reading": "くう",
        "message": "物事に、決まった形はない。だから「こうなるに違いない」という思いこみから、自由になれる。",
        "mood_group": "不安",
        "kind": "大乗仏教",
        "source": "般若心経",
    },

    # ===== 怒り =====
    {
        "name": "二の矢",
        "reading": "にのや",
        "message": "出来事は一の矢。思い返して自分を刺す二の矢は、受けなくていい。",
        "mood_group": "怒り",
        "kind": "初期仏教",
        "source": "相応部経典",
    },
    {
        "name": "怨みは怨みで消えない",
        "reading": "うらみはうらみできえない",
        "message": "怒りに怒りで返しても、終わらない。手放したときに、はじめて静まる。",
        "mood_group": "怒り",
        "kind": "初期仏教",
        "source": "ダンマパダ",
    },
    {
        "name": "無我",
        "reading": "むが",
        "message": "「こうでなければ」と握りしめているものも、本当は移り変わっている。少し手をゆるめてみよう。",
        "mood_group": "怒り",
        "kind": "初期仏教",
        "source": "諸法無我(三法印)",
    },

    # ===== 悲しみ =====
    {
        "name": "慈しみ",
        "reading": "いつくしみ",
        "message": "すべての生きものの幸せを願う気持ちを、自分にも向けてよい。",
        "mood_group": "悲しみ",
        "kind": "初期仏教",
        "source": "慈経(スッタニパータ)",
    },
    {
        "name": "犀の角",
        "reading": "さいのつの",
        "message": "人の歩みと比べなくていい。犀の角のように、自分の道をただひとり歩めばいい。",
        "mood_group": "悲しみ",
        "kind": "初期仏教",
        "source": "スッタニパータ",
    },
    {
        "name": "一切衆生悉有仏性",
        "reading": "いっさいしゅじょうしつうぶっしょう",
        "message": "誰の中にも、目覚める力がある。もちろん、あなたの中にも。",
        "mood_group": "悲しみ",
        "kind": "大乗仏教",
        "source": "大般涅槃経",
    },

    # ===== 混乱 =====
    {
        "name": "毒矢のたとえ",
        "reading": "どくやのたとえ",
        "message": "考えこむより先に、目の前のひとつから手をつける。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "中部経典",
    },
    {
        "name": "正念",
        "reading": "しょうねん",
        "message": "今、この瞬間の自分に気づく。書き出すことは、その練習になる。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "八正道",
    },
    {
        "name": "中道",
        "reading": "ちゅうどう",
        "message": "がんばりすぎず、なまけすぎず。ちょうどよい真ん中を歩けばいい。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "初転法輪",
    },
    {
        "name": "自灯明",
        "reading": "じとうみょう",
        "message": "迷ったときは、自分自身と、大切にしている教えを灯りにして進めばいい。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "大般涅槃経(パーリ)",
    },
    {
        "name": "自利利他",
        "reading": "じりりた",
        "message": "自分を大切にすることと、人のためになることは、両方そろって意味がある。まず自分を休ませよう。",
        "mood_group": "混乱",
        "kind": "大乗仏教",
        "source": "",
    },

    # ===== おだやか =====
    {
        "name": "インドラの網",
        "reading": "いんどらのあみ",
        "message": "網の結び目の宝石のように、あなたも世界とつながり、映し合っている。",
        "mood_group": "おだやか",
        "kind": "大乗仏教",
        "source": "華厳経",
    },
    {
        "name": "縁起",
        "reading": "えんぎ",
        "message": "すべては、つながり合って生まれている。今のおだやかさも、たくさんのご縁のおかげ。",
        "mood_group": "おだやか",
        "kind": "初期仏教",
        "source": "",
    },
    {
        "name": "日日是好日",
        "reading": "にちにちこれこうじつ",
        "message": "晴れの日も雨の日も、どの一日もかけがえのない一日。",
        "mood_group": "おだやか",
        "kind": "大乗仏教",
        "source": "碧巌録(禅)",
    },
]

with app.app_context():
    # すでにデータベースに入っている教えを、名前で引けるようにする(例:{"無常": 無常の教え, ...})
    teachings_by_name = {teaching.name: teaching for teaching in Teaching.query.all()}

    added = 0    # 新しく足した数
    filled = 0   # 読みがなを入れた数
    for item in SAMPLE_TEACHINGS:
        existing = teachings_by_name.get(item["name"])   # なければ None
        if existing is None:
            # まだ入っていない名前の教えは、足す
            db.session.add(Teaching(**item))
            added += 1
        elif not existing.reading and item["reading"]:
            # すでに入っていて、読みがなが空なら、読みがなだけ入れる
            existing.reading = item["reading"]
            filled += 1

    db.session.commit()
    print(f"{added}個の教えを追加し、{filled}個の教えに読みがなを入れました。")
