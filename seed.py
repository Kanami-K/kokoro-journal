# 大事な教えをまとめておくファイル(教えの「原本」)
# データベースはGitHubに上げないので、ここに書いておけば、どのPCでも同じ教えを入れられる
#
# 使い方:ターミナルで  python seed.py
# - まだデータベースに入っていない名前の教えだけを足す(何度実行しても二重にならない)
# - すでに入っている教えのことばを、ここで書きかえても、データベースの方は変わらない
#   (登録済みの教えを直すのは、段階④で作る「編集」の画面で行う)
from app import app
from models import db, Teaching

SAMPLE_TEACHINGS = [
    # ===== 不安 =====
    {
        "name": "無常",
        "message": "変わらないものは、何ひとつない。今の不安も、ずっとは続かない。",
        "mood_group": "不安",
        "kind": "初期仏教",
        "source": "諸行無常(三法印)",
    },
    {
        "name": "一夜賢者の偈",
        "message": "過ぎたことを追わず、まだ来ないことを思いわずらわない。今日、この時を生きればいい。",
        "mood_group": "不安",
        "kind": "初期仏教",
        "source": "中部経典",
    },
    {
        "name": "空",
        "message": "物事に、決まった形はない。だから「こうなるに違いない」という思いこみから、自由になれる。",
        "mood_group": "不安",
        "kind": "大乗仏教",
        "source": "般若心経",
    },

    # ===== 怒り =====
    {
        "name": "二の矢",
        "message": "出来事は一の矢。思い返して自分を刺す二の矢は、受けなくていい。",
        "mood_group": "怒り",
        "kind": "初期仏教",
        "source": "相応部経典",
    },
    {
        "name": "怨みは怨みで消えない",
        "message": "怒りに怒りで返しても、終わらない。手放したときに、はじめて静まる。",
        "mood_group": "怒り",
        "kind": "初期仏教",
        "source": "ダンマパダ",
    },
    {
        "name": "無我",
        "message": "「こうでなければ」と握りしめているものも、本当は移り変わっている。少し手をゆるめてみよう。",
        "mood_group": "怒り",
        "kind": "初期仏教",
        "source": "諸法無我(三法印)",
    },

    # ===== 悲しみ =====
    {
        "name": "慈しみ",
        "message": "すべての生きものの幸せを願う気持ちを、自分にも向けてよい。",
        "mood_group": "悲しみ",
        "kind": "初期仏教",
        "source": "慈経(スッタニパータ)",
    },
    {
        "name": "犀の角",
        "message": "人の歩みと比べなくていい。犀の角のように、自分の道をただひとり歩めばいい。",
        "mood_group": "悲しみ",
        "kind": "初期仏教",
        "source": "スッタニパータ",
    },
    {
        "name": "一切衆生悉有仏性",
        "message": "誰の中にも、目覚める力がある。もちろん、あなたの中にも。",
        "mood_group": "悲しみ",
        "kind": "大乗仏教",
        "source": "大般涅槃経",
    },

    # ===== 混乱 =====
    {
        "name": "毒矢のたとえ",
        "message": "考えこむより先に、目の前のひとつから手をつける。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "中部経典",
    },
    {
        "name": "正念",
        "message": "今、この瞬間の自分に気づく。書き出すことは、その練習になる。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "八正道",
    },
    {
        "name": "中道",
        "message": "がんばりすぎず、なまけすぎず。ちょうどよい真ん中を歩けばいい。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "初転法輪",
    },
    {
        "name": "自灯明",
        "message": "迷ったときは、自分自身と、大切にしている教えを灯りにして進めばいい。",
        "mood_group": "混乱",
        "kind": "初期仏教",
        "source": "大般涅槃経(パーリ)",
    },
    {
        "name": "自利利他",
        "message": "自分を大切にすることと、人のためになることは、両方そろって意味がある。まず自分を休ませよう。",
        "mood_group": "混乱",
        "kind": "大乗仏教",
        "source": "",
    },

    # ===== おだやか =====
    {
        "name": "インドラの網",
        "message": "網の結び目の宝石のように、あなたも世界とつながり、映し合っている。",
        "mood_group": "おだやか",
        "kind": "大乗仏教",
        "source": "華厳経",
    },
    {
        "name": "縁起",
        "message": "すべては、つながり合って生まれている。今のおだやかさも、たくさんのご縁のおかげ。",
        "mood_group": "おだやか",
        "kind": "初期仏教",
        "source": "",
    },
    {
        "name": "日日是好日",
        "message": "晴れの日も雨の日も、どの一日もかけがえのない一日。",
        "mood_group": "おだやか",
        "kind": "大乗仏教",
        "source": "碧巌録(禅)",
    },
]

with app.app_context():
    # すでにデータベースに入っている教えの名前を集める(例:{"無常", "二の矢", ...})
    existing_names = {teaching.name for teaching in Teaching.query.all()}

    added = 0
    for item in SAMPLE_TEACHINGS:
        # まだ入っていない名前の教えだけを足す
        if item["name"] not in existing_names:
            db.session.add(Teaching(**item))
            added += 1

    db.session.commit()
    skipped = len(SAMPLE_TEACHINGS) - added
    print(f"{added}個の教えを追加しました。(すでに入っていた{skipped}個は、そのままにしました)")