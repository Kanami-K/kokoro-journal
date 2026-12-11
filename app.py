from flask import Flask, render_template, request, redirect, url_for
from datetime import datetime

from moods import MOOD_GROUPS, KINDS, GROUP_KEYS, find_group
from models import db
import db as repo   # データの読み書き(Repository)
import services     # アプリのルール(Service)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///journal.db"
db.init_app(app)

# テーブルがまだなければ作る(teachings と advices が新しく作られる)
with app.app_context():
    db.create_all()


def make_today_text():
    """「12月11日(金)」のような今日の日付の文字を作る"""
    now = datetime.now()
    weekday = "月火水木金土日"[now.weekday()]
    return f"{now.month}月{now.day}日({weekday})"


# ===== こころのなか =====

def render_index(error=None):
    """こころのなか の画面を表示する"""
    bubbles = []
    for entry in repo.get_heart_entries():
        group = find_group(entry.mood)
        bubbles.append({"mood": entry.mood, "note": entry.note, "group_key": group["key"]})

    return render_template(
        "index.html",
        active="heart",
        today=make_today_text(),
        mood_groups=MOOD_GROUPS,
        bubbles=bubbles,
        error=error,
    )


@app.route("/")
def index():
    return render_index()


@app.route("/entries", methods=["POST"])
def add_entry():
    mood = request.form.get("mood", "")
    note = request.form.get("note", "").strip()

    if find_group(mood) is None:
        return render_index(error="気持ちをひとつ選んでください。")
    if len(note) > 200:
        return render_index(error="ひとことは200文字までにしてください。")

    repo.add_entry(mood, note)
    return redirect(url_for("index"))


@app.route("/reset", methods=["POST"])
def reset():
    repo.add_reset()
    return redirect(url_for("index"))


# ===== 助言 =====

@app.route("/advice", methods=["POST"])
def advice():
    """助言をもらう(POST)。教えを選んで記録し、助言の画面へ移動する"""
    entries = repo.get_heart_entries()

    # こころのなか が空のとき(設計書の「困ったときの決まり」)
    if not entries:
        return render_index(error="まず、今の気持ちを置いてみよう。")

    # いちばん多いグループを決める(services.py のルール)
    moods = [entry.mood for entry in entries]
    group_name = services.choose_group(moods)

    # そのグループの教えから1つ選ぶ。なければ全部の教えから
    teaching = services.pick_teaching(
        repo.get_teachings_by_group(group_name),
        repo.get_all_teachings(),
    )
    if teaching is None:
        return render_index(error="教えがまだ登録されていません。「教え」の画面から登録してください。")

    new_advice = repo.add_advice(teaching.id, group_name)
    # 処理のあとは、助言の画面へ移動する(二重送信を防ぐ)
    return redirect(url_for("show_advice", advice_id=new_advice.id))


@app.route("/advice/<int:advice_id>")
def show_advice(advice_id):
    """助言の画面(GET)。<int:advice_id> はURLの中の番号。Springの @PathVariable と同じ"""
    advice_record = repo.get_advice(advice_id)
    return render_template(
        "advice.html",
        active="heart",
        advice=advice_record,
        teaching=advice_record.teaching,
    )


# ===== 教え =====

# 教えのフォームの最初の状態
EMPTY_TEACHING_FORM = {
    "name": "",
    "message": "",
    "mood_group": MOOD_GROUPS[0]["name"],
    "kind": KINDS[0],
    "source": "",
}


def render_teachings(form, error=None):
    """教えの画面を表示する"""
    return render_template(
        "teachings.html",
        active="teachings",
        teachings=repo.get_all_teachings(),
        mood_groups=MOOD_GROUPS,
        kinds=KINDS,
        group_keys=GROUP_KEYS,
        form=form,     # 入力エラーのとき、入力した内容を消さずに残すため
        error=error,
    )


@app.route("/teachings", methods=["GET", "POST"])
def teachings():
    """GET:教えの一覧と登録フォーム / POST:教えを登録する"""
    if request.method == "POST":
        form = {
            "name": request.form.get("name", "").strip(),
            "message": request.form.get("message", "").strip(),
            "mood_group": request.form.get("mood_group", ""),
            "kind": request.form.get("kind", ""),
            "source": request.form.get("source", "").strip(),
        }
        error = services.validate_teaching(form)
        if error:
            return render_teachings(form, error)

        repo.add_teaching(form["name"], form["message"], form["mood_group"], form["kind"], form["source"])
        return redirect(url_for("teachings"))

    return render_teachings(dict(EMPTY_TEACHING_FORM))

# ===== きろく(段階④-1で追加) =====

@app.route("/records")
def records():
    """きろくの画面(GET)"""
    days = services.build_daily_records(
        repo.get_all_entries(),
        repo.get_all_resets(),
        repo.get_all_advices(),
    )
    return render_template("records.html", active="records", days=days)

if __name__ == "__main__":
    app.run(debug=True)