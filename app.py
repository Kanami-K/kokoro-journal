import os
import secrets
from contextlib import contextmanager

from flask import Flask, render_template, request, redirect, url_for
from flask_login import LoginManager, login_user, logout_user, current_user

from moods import MOOD_GROUPS, GROUP_KEYS, MY_KINDS, find_group
from models import db
import db as repo   # データの読み書き(Repository)
import services     # アプリのルール(Service)
from seed import run_seed   # 教えの原本(起動するたびに、データベースの教えを原本に合わせる)
from clock import now_jst   # 今の日本時間(12/26)

try:
    import fcntl    # ファイルに「使用中」の札をかける部品。Linux(サーバー)にだけある
except ImportError:
    fcntl = None    # Windows(自分のPC)にはないので、札なしで進める

app = Flask(__name__)


# ===== 設定 =====
# instance フォルダ:app.py と同じ場所にできる、そのPC(サーバー)だけのファイル置き場。
#   データベースと秘密の鍵をここに置く。GitHubにもzipにも入れない(.gitignore で除外している)
#   サーバーには自分のPCのファイルが届かないので、サーバーのデータは上書きされずに残る
os.makedirs(app.instance_path, exist_ok=True)


def load_secret_key():
    """ログインの情報を守るための「秘密の鍵」を返す。
    初めて起動したときに作ってファイルに保存し、次からはそのファイルを読む。
    コードに直接書くと、GitHubで誰でも見られてしまうため、こうしている"""
    path = os.path.join(app.instance_path, "secret_key.txt")
    try:
        # "x":ファイルがまだないときだけ作る。同時に2つ起動しても、作れるのは1つだけ
        with open(path, "x", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))   # 予想できない64文字の鍵
    except FileExistsError:
        pass   # もうある(2回目からの起動)
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


@contextmanager
def startup_lock():
    """起動の準備(テーブル作り・教えの登録)を、1つずつ順番にするための札。
    サーバーでは、アプリが同時に何個か起動することがある。
    同時にテーブルを作ったり教えを足したりすると、エラーや二重登録になるので、順番待ちにする"""
    if fcntl is None:
        yield
        return
    with open(os.path.join(app.instance_path, "startup.lock"), "w") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)   # 札がかかっていたら、外れるまで待つ
        try:
            yield
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)   # 札を外す


app.config["SECRET_KEY"] = load_secret_key()
# ログインの情報を入れるクッキーの設定(12/26)
#   SAMESITE="Lax":ほかのサイトから、勝手にこのアプリへ送信させる攻撃(CSRF)を防ぎやすくする
#   HTTPONLY:JavaScript からクッキーを読めないようにする(Flask では最初から True だが、分かるように書いておく)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_HTTPONLY"] = True
# データベースは instance フォルダの journal.db(これまでと同じ場所なので、今のデータはそのまま使える)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "journal.db")
db.init_app(app)

with app.app_context(), startup_lock():
    db.create_all()               # テーブルがなければ作る
    repo.ensure_teaching_columns()  # 前から使っているデータベースに「読みがな」「合う気持ち」の列を足す
    repo.ensure_owner_columns()     # 気持ち・リセット・助言に「誰のものか」の列を足す(12/26)
    repo.ensure_level_columns()     # 気持ちの大きさ・いちばん重かった気持ちの列を足す(12/28)
    repo.give_orphans_to_first_user()  # 持ち主のない古いデータを、最初のアカウントのものにする(12/26)
    repo.rename_old_moods()         # 名前を変えた気持ち(こわい→怖い など)を書きかえる(12/28)
    # 教えを原本(seed.py)に合わせる。サーバーでは python seed.py を打てないので、起動のたびに自動でする
    # (python seed.py --dry-run でお試しするときは、ここは飛ばす)
    if os.environ.get("UTAKATA_SKIP_SEED") != "1":
        try:
            run_seed()
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

# ===== ログイン(12/26 追加)=====
# Flask-Login:「誰がログインしているか」を覚えておく部品(Spring Security のような役割)
login_manager = LoginManager(app)

# ログインしていなくても開ける画面(関数の名前)。static は CSS などのファイル
PUBLIC_ENDPOINTS = {"login", "register", "privacy", "static"}


@login_manager.user_loader
def load_user(user_id):
    """クッキーに入っているアカウントの番号から、アカウントを取り出す(Flask-Login が毎回呼ぶ)"""
    return repo.get_user(int(user_id))


@app.before_request
def require_login():
    """どの画面を開く前にも、ここを通る。ログインしていなければ、ログイン画面へ移す。
    判定は request.endpoint(関数の名前)でする。
    サーバーではURLの前に /f/学期/学生番号/アプリ名 がつくため、URLの文字でくらべると一致しない(先生のマニュアルより)"""
    if request.endpoint in PUBLIC_ENDPOINTS or current_user.is_authenticated:
        return None
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    """GET:新規登録の画面 / POST:アカウントを作って、そのままログインする"""
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        password_again = request.form.get("password_again", "")
        agreed = request.form.get("agreed") == "yes"

        error = services.validate_registration(
            username, password, password_again, agreed,
            name_taken=repo.find_user_by_name(username) is not None,
        )
        if error:
            # パスワードは画面に戻さない(もう一度入力してもらう)
            return render_template("register.html", error=error, username=username)

        user = repo.add_user(username, password)
        # 最初のアカウントなら、持ち主のない古いデータをこの人のものにする(2人目からは何も起きない)
        repo.give_orphans_to_first_user()
        login_user(user)
        return redirect(url_for("index"))

    return render_template("register.html", error=None, username="")


@app.route("/login", methods=["GET", "POST"])
def login():
    """GET:ログインの画面 / POST:ユーザー名とパスワードを確かめて、ログインする"""
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = repo.find_user_by_name(username) if username else None

        if user is None or not user.check_password(password):
            # 「ユーザー名がない」のか「パスワードがちがう」のかは、わざと教えない
            # (教えると、登録されているユーザー名を調べられてしまうため)
            return render_template("login.html", error="ユーザー名かパスワードがちがいます。", username=username)

        login_user(user)
        return redirect(url_for("index"))

    return render_template("login.html", error=None, username="")


@app.route("/logout", methods=["POST"])
def logout():
    """ログアウトする(POST)。ボタンで送る形にして、リンクを開いただけでログアウトされないようにする"""
    logout_user()
    return redirect(url_for("login"))


@app.route("/privacy")
def privacy():
    """プライバシーについての画面(ログインしていなくても見られる)"""
    return render_template("privacy.html", active="privacy")


# ===== こころのなか =====

def render_index(error=None, selected_mood="", selected_level=services.DEFAULT_LEVEL):
    """こころのなか の画面を表示する"""
    # 一覧にない気持ち(あとで一覧から消した気持ちなど)は、泡にしない
    entries = [e for e in repo.get_heart_entries(current_user.id) if find_group(e.mood)]
    notes = {}   # 気持ちごとの「ひとこと」(泡にカーソルを合わせたときに出す)
    for e in entries:
        if e.note:
            notes.setdefault(e.mood, []).append(e.note)

    # 12/28 同じ気持ちは1つの泡にまとめ、大きさの合計で泡の大きさを決める
    merged = services.merge_heart(entries)
    bubbles = []
    for item in merged:
        diameter = services.bubble_diameter(item["total"], len(merged))
        bubbles.append({
            "mood": item["mood"],
            "total": item["total"],
            "count": item["count"],
            "note": " / ".join(notes.get(item["mood"], [])),
            "group_key": find_group(item["mood"])["key"],
            "diameter": diameter,
            "font_size": services.bubble_font_size(diameter),
        })
    # グラフ「こころの中の気持ちの割合」。色はその気持ちの大分類の色にするので、大分類の key もつける
    ratios = [dict(row, group_key=find_group(row["mood"])["key"]) for row in services.heart_ratios(merged)]

    return render_template(
        "index.html",
        active="heart",
        today=services.format_date_jp(now_jst().date()),
        mood_groups=MOOD_GROUPS,
        bubbles=bubbles,
        ratios=ratios,
        heart_class=services.heart_size_class(len(bubbles)),   # 泡が多いときは、すき間をせまくする
        error=error,
        selected_mood=selected_mood,     # エラーのとき、選んでいた気持ちを選んだままにする
        selected_level=selected_level,   # エラーのとき、選んでいた大きさを選んだままにする
        levels=range(services.LEVEL_MIN, services.LEVEL_MAX + 1),
        level_sizes=level_preview_sizes(),
    )


def level_preview_sizes():
    """大きさの見本の泡の直径(大きさ → px)。画面の見本と、JavaScript で大きさを変えるときに使う"""
    return {n: services.bubble_diameter(n, 1) for n in range(services.LEVEL_MIN, services.LEVEL_MAX + 1)}


@app.route("/")
def index():
    return render_index()


def read_level():
    """送られてきた「気持ちの大きさ」を整数で返す。数字でなければ None(入力チェックでエラーにする)"""
    return request.form.get("level", type=int)


@app.route("/entries", methods=["POST"])
def add_entry():
    mood = request.form.get("mood", "")
    note = request.form.get("note", "").strip()
    level = read_level()

    error = services.validate_entry(mood, note, level)
    if error:
        return render_index(error=error, selected_mood=mood, selected_level=level or services.DEFAULT_LEVEL)

    repo.add_entry(current_user.id, mood, note, level)
    return redirect(url_for("index"))


@app.route("/heart/delete", methods=["POST"])
def delete_heart_mood():
    """泡の × から、その気持ちを、こころのなかから全部消す(12/28)。
    同じ気持ちは1つの泡にまとめているので、まとめた分を全部消す"""
    repo.delete_heart_mood(current_user.id, request.form.get("mood", ""))
    return redirect(url_for("index"))


@app.route("/reset", methods=["POST"])
def reset():
    # こころのなか が空のときは、リセットしても意味がないので記録しない
    # (きろくに、中身のない「ここでリセット」が増えないように)
    if repo.get_heart_entries(current_user.id):
        repo.add_reset(current_user.id)
    return redirect(url_for("index"))


# ===== 助言 =====

@app.route("/advice", methods=["POST"])
def advice():
    """助言をもらう(POST)"""
    entries = repo.get_heart_entries(current_user.id)
    if not entries:
        return render_index(error="まず、今の気持ちを置いてみよう。")

    # 12/28 同じ気持ちの大きさを足して、いちばん重い気持ちに合う教えを出す(同じ重さなら、初めに置いた方)
    heaviest = services.choose_heaviest(services.merge_heart([e for e in entries if find_group(e.mood)]))
    if heaviest is None:
        return render_index(error="まず、今の気持ちを置いてみよう。")
    mood = heaviest["mood"]
    group_name = find_group(mood)["name"]

    # 「ほかの教えも見る」から来たときは、今表示している教えの番号が送られてくる
    exclude_id = request.form.get("exclude_id", type=int)

    teaching = services.pick_teaching(
        # 候補は「みんなの教え + 自分の教え」(12/28)
        repo.get_usable_teachings_by_group(group_name, current_user.id),
        repo.get_usable_teachings(current_user.id),
        mood=mood,
        exclude_id=exclude_id,
    )
    if teaching is None:
        return render_index(error="教えがまだ登録されていません。")

    new_advice = repo.add_advice(current_user.id, teaching.id, group_name, mood, heaviest["total"])
    return redirect(url_for("show_advice", advice_id=new_advice.id))


@app.route("/advice/<int:advice_id>")
def show_advice(advice_id):
    """助言の画面(GET)"""
    advice_record = repo.get_advice(advice_id, current_user.id)

    # 教えが削除されていたら、表示できないので、きろくの画面へ
    if advice_record.teaching is None:
        return redirect(url_for("records"))

    return render_template(
        "advice.html",
        active="heart",
        advice=advice_record,
        teaching=advice_record.teaching,
    )


# ===== きろく =====

@app.route("/records")
def records():
    """きろくの画面(GET)"""
    days = services.build_daily_records(
        repo.get_all_entries(current_user.id),
        repo.get_all_resets(current_user.id),
        repo.get_all_advices(current_user.id),
    )
    return render_template("records.html", active="records", days=days)


@app.route("/entries/<int:entry_id>/edit", methods=["GET", "POST"])
def edit_entry(entry_id):
    """GET:気持ちの編集画面 / POST:気持ちを書きかえる"""
    entry = repo.get_entry(entry_id, current_user.id)   # 自分の気持ちだけ。ほかの人のものなら404

    if request.method == "POST":
        form = {
            "mood": request.form.get("mood", ""),
            "note": request.form.get("note", "").strip(),
            "level": read_level(),
        }
        error = services.validate_entry(form["mood"], form["note"], form["level"])
        if error:
            return render_entry_edit(entry, form, error)
        repo.update_entry(entry, form["mood"], form["note"], form["level"])
        return redirect(url_for("records"))

    return render_entry_edit(entry, {"mood": entry.mood, "note": entry.note, "level": entry.level})


def render_entry_edit(entry, form, error=None):
    """気持ちの編集画面を表示する"""
    return render_template(
        "entry_edit.html", active="records",
        entry=entry, form=form, mood_groups=MOOD_GROUPS, error=error,
        levels=range(services.LEVEL_MIN, services.LEVEL_MAX + 1),
        level_sizes=level_preview_sizes(),
    )


@app.route("/entries/<int:entry_id>/delete", methods=["POST"])
def delete_entry(entry_id):
    """気持ちを削除する(POST)。
    こころのなかの泡から消したときは、こころのなかに戻る。それ以外は、きろくに戻る"""
    repo.delete_entry(repo.get_entry(entry_id, current_user.id))   # 自分の気持ちだけ消せる
    if request.form.get("back") == "heart":
        return redirect(url_for("index"))
    return redirect(url_for("records"))


@app.route("/records/session/delete", methods=["POST"])
def delete_session():
    """きろくの「1回分」(気持ちと助言)を、まとめて削除する(POST)(12/28)。
    番号は画面から送られてくるが、消すのはログインしている人のものだけ(db.delete_session で確かめる)"""
    entry_ids = request.form.getlist("entry_ids", type=int)
    advice_ids = request.form.getlist("advice_ids", type=int)
    repo.delete_session(current_user.id, entry_ids, advice_ids)
    return redirect(url_for("records"))


# ===== 教え =====
# 12/25 みんなの教えの原本は seed.py にした(直すときは seed.py を直して、再デプロイする)。画面では見るだけ。
# 12/28 アカウントごとの「自分の教え」を、登録・編集・削除できるようにした(その人にだけ見える)

# 入力欄が空のときの初めの値
EMPTY_TEACHING_FORM = {"name": "", "reading": "", "message": "", "mood_group": "", "kind": "その他", "source": "", "moods": []}


@app.route("/teachings")
def teachings():
    """教えの一覧。?tab=mine なら「自分の教え」、それ以外は「みんなの教え」を表示する"""
    tab = "mine" if request.args.get("tab") == "mine" else "shared"
    return render_template(
        "teachings.html",
        active="teachings",
        tab=tab,
        shared_teachings=repo.get_shared_teachings(),
        my_teachings=repo.get_my_teachings(current_user.id),
        group_keys=GROUP_KEYS,
    )


def read_teaching_form():
    """送られてきた入力を、辞書にまとめて返す"""
    moods = request.form.getlist("moods")   # チェックボックスは、選んだぶんだけリストで届く
    # いちばん近いグループは、最初に選んだ気持ちのグループにする(自分の教えでは、入力しなくてよいように)
    first_group = find_group(moods[0]) if moods else None
    return {
        "name": request.form.get("name", "").strip(),
        "reading": request.form.get("reading", "").strip(),
        "message": request.form.get("message", "").strip(),
        "mood_group": first_group["name"] if first_group else "",
        "kind": request.form.get("kind", ""),
        "source": request.form.get("source", "").strip(),
        "moods": moods,
    }


def render_teaching_form(form, error=None, teaching=None):
    """自分の教えの入力画面を表示する。teaching があれば編集、なければ新しく登録"""
    return render_template(
        "teaching_edit.html",
        active="teachings",
        form=form,
        error=error,
        teaching=teaching,
        mood_groups=MOOD_GROUPS,
        kinds=MY_KINDS,
    )


@app.route("/teachings/new", methods=["GET", "POST"])
def new_teaching():
    """GET:自分の教えの登録画面 / POST:自分の教えを保存する"""
    if request.method == "POST":
        form = read_teaching_form()
        error = services.validate_my_teaching(form, repo.get_my_teaching_names(current_user.id))
        if error:
            return render_teaching_form(form, error)
        repo.add_my_teaching(current_user.id, form)
        return redirect(url_for("teachings", tab="mine"))
    return render_teaching_form(dict(EMPTY_TEACHING_FORM))


@app.route("/teachings/<int:teaching_id>/edit", methods=["GET", "POST"])
def edit_teaching(teaching_id):
    """GET:自分の教えの編集画面 / POST:書きかえる。みんなの教えや、ほかの人の教えは404"""
    teaching = repo.get_my_teaching(teaching_id, current_user.id)
    if request.method == "POST":
        form = read_teaching_form()
        names = repo.get_my_teaching_names(current_user.id, exclude_id=teaching.id)
        error = services.validate_my_teaching(form, names)
        if error:
            return render_teaching_form(form, error, teaching)
        repo.update_teaching(teaching, form)
        return redirect(url_for("teachings", tab="mine"))

    form = {
        "name": teaching.name, "reading": teaching.reading, "message": teaching.message,
        "mood_group": teaching.mood_group, "kind": teaching.kind, "source": teaching.source,
        "moods": teaching.mood_list,
    }
    return render_teaching_form(form, teaching=teaching)


@app.route("/teachings/<int:teaching_id>/delete", methods=["POST"])
def delete_teaching(teaching_id):
    """自分の教えを削除する(POST)。みんなの教えや、ほかの人の教えは404"""
    repo.delete_teaching(repo.get_my_teaching(teaching_id, current_user.id))
    return redirect(url_for("teachings", tab="mine"))


if __name__ == "__main__":
    # 自分のPCで python app.py と打ったときだけ、ここを通る
    # (サーバーでは gunicorn が app を読み込んで動かすので、ここは通らない)
    # debug(エラーの詳しい表示・自動再読み込み)は、環境変数 UTAKATA_DEBUG が 1 のときだけ ON にする
    app.run(debug=os.environ.get("UTAKATA_DEBUG") == "1")
