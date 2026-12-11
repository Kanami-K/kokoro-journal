from flask import Flask, render_template, request, redirect, url_for
from datetime import datetime

from moods import MOOD_GROUPS, find_group
from models import db
import db as repo  # db.py を repo という名前で使う(models の db と名前がぶつからないように)

app = Flask(__name__)

# データベースの場所を決める
# sqlite:///journal.db と書くと、instance フォルダの中に journal.db ができる
# (instance フォルダは .gitignore で Git に入れないようにしてある)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///journal.db"

# models.py の db と、この Flask アプリをつなぐ
db.init_app(app)

# テーブルがまだなければ作る(すでにあれば何もしない)
with app.app_context():
    db.create_all()


def render_index(error=None):
    """こころのなか の画面を表示する"""
    now = datetime.now()
    weekday = "月火水木金土日"[now.weekday()]
    today_text = f"{now.month}月{now.day}日({weekday})"

    # データベースから、こころのなかの気持ちを取り出して、泡にする
    bubbles = []
    for entry in repo.get_heart_entries():
        group = find_group(entry.mood)
        bubbles.append({
            "mood": entry.mood,
            "note": entry.note,
            "group_key": group["key"],
        })

    return render_template(
        "index.html",
        active="heart",
        today=today_text,
        mood_groups=MOOD_GROUPS,
        bubbles=bubbles,
        error=error,
    )


# 画面を表示する(GET)
@app.route("/")
def index():
    return render_index()


# 気持ちを置く(POST)
@app.route("/entries", methods=["POST"])
def add_entry():
    mood = request.form.get("mood", "")
    note = request.form.get("note", "").strip()

    # 入力チェック
    if find_group(mood) is None:
        return render_index(error="気持ちをひとつ選んでください。")
    if len(note) > 200:
        return render_index(error="ひとことは200文字までにしてください。")

    # データベースに保存する
    repo.add_entry(mood, note)
    return redirect(url_for("index"))


# リセットする(POST)
@app.route("/reset", methods=["POST"])
def reset():
    # 気持ちは消さずに、リセットした時刻を記録する
    repo.add_reset()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)