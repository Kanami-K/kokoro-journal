# Flaskの部品を読み込む
# request:フォームから送られた値を受け取る
# redirect / url_for:処理のあとで別の画面へ移動する
from flask import Flask, render_template, request, redirect, url_for
from datetime import datetime

# 自分で作った moods.py から、気持ちの一覧と探す関数を読み込む
from moods import MOOD_GROUPS, find_group

app = Flask(__name__)

# 段階②だけの「仮の置き場」
# 置いた気持ちを、このリストにためていく(サーバーを止めると消える)
# 段階③で、ここをデータベースに置きかえる
heart = []


def render_index(error=None):
    """こころのなか の画面を表示する。
    表示するときと、入力エラーのときの両方で使うので、関数にまとめた。"""
    now = datetime.now()
    weekday = "月火水木金土日"[now.weekday()]  # weekday() は月曜=0、日曜=6
    today_text = f"{now.month}月{now.day}日({weekday})"

    # 泡として表示するために、気持ちごとにグループ(色)をつける
    bubbles = []
    for entry in heart:
        group = find_group(entry["mood"])
        bubbles.append({
            "mood": entry["mood"],
            "note": entry["note"],
            "group_key": group["key"],
        })

    return render_template(
        "index.html",
        active="heart",            # メニューのどれを目立たせるか
        today=today_text,
        mood_groups=MOOD_GROUPS,   # 気持ちのボタンを並べるため
        bubbles=bubbles,           # こころのなかの泡
        error=error,               # エラーメッセージ(なければ None)
    )


# 画面を表示する(GET)
@app.route("/")
def index():
    return render_index()


# 気持ちを置く(POST)
# Springの @PostMapping("/entries") と同じ
@app.route("/entries", methods=["POST"])
def add_entry():
    # フォームから送られた値を受け取る(Springの @RequestParam と同じ)
    mood = request.form.get("mood", "")
    note = request.form.get("note", "").strip()  # strip():前後の空白を取る

    # 入力チェック:一覧にある気持ちが選ばれているか
    if find_group(mood) is None:
        return render_index(error="気持ちをひとつ選んでください。")

    # 入力チェック:ひとことが長すぎないか
    if len(note) > 200:
        return render_index(error="ひとことは200文字までにしてください。")

    # こころのなかに置く
    heart.append({"mood": mood, "note": note, "created_at": datetime.now()})

    # 処理が終わったら、画面へ移動する(二重送信を防ぐ)
    # Springの return "redirect:/"; と同じ
    return redirect(url_for("index"))


# リセットする(POST)
@app.route("/reset", methods=["POST"])
def reset():
    heart.clear()  # リストを空にする
    return redirect(url_for("index"))


# このファイルを直接実行したときだけ、サーバーを起動する
if __name__ == "__main__":
    app.run(debug=True)