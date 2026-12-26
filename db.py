# データの読み書きをまとめたファイル(JavaのRepositoryと同じ役割)
from datetime import datetime

from sqlalchemy import inspect, text

from models import db, User, Entry, Reset, Teaching, Advice


# ===== テーブルの準備 =====

def ensure_teaching_columns():
    """teachings テーブルに、あとから足した列がなければ、足す。
    - reading(読みがな):12/11 に追加
    - moods(合う気持ち):12/16 に追加
    db.create_all() は「テーブルがないときに作る」だけで、あとから列を足してはくれない。
    そのため、前から使っているデータベースには、ここで列を足す(今あるデータは消えない)。
    Spring Boot の ddl-auto=update が自動でやってくれていたことを、自分で書いているイメージ"""
    columns = [column["name"] for column in inspect(db.engine).get_columns("teachings")]
    if "reading" not in columns:
        db.session.execute(text("ALTER TABLE teachings ADD COLUMN reading VARCHAR(40) NOT NULL DEFAULT ''"))
    if "moods" not in columns:
        db.session.execute(text("ALTER TABLE teachings ADD COLUMN moods VARCHAR(100) NOT NULL DEFAULT ''"))
    db.session.commit()


# ===== アカウント(12/26 追加)=====

def get_user(user_id):
    """番号からアカウントを取り出す。なければ None(Flask-Login が、ログインしている人を調べるときに使う)"""
    return db.session.get(User, user_id)


def find_user_by_name(username):
    """ユーザー名からアカウントを探す。大文字・小文字はちがいとして数えない(Utakata と utakata は同じ人)。
    なければ None"""
    return User.query.filter(db.func.lower(User.username) == username.lower()).first()


def add_user(username, password):
    """アカウントを1つ作って、作ったアカウントを返す"""
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


# ===== 気持ち・リセット =====

def add_entry(mood, note):
    """気持ちを1つ保存する"""
    db.session.add(Entry(mood=mood, note=note))
    db.session.commit()


def add_reset():
    """リセットした記録を1つ保存する"""
    db.session.add(Reset())
    db.session.commit()


def get_heart_entries():
    """こころのなか に表示する気持ち(今日の、最後のリセットより後)を、古い順に返す"""
    now = datetime.now()
    start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    last_reset = (
        Reset.query
        .filter(Reset.reset_at >= start_of_today)
        .order_by(Reset.reset_at.desc())
        .first()
    )
    since = start_of_today if last_reset is None else last_reset.reset_at

    return (
        Entry.query
        .filter(Entry.created_at >= since)
        .order_by(Entry.created_at)
        .all()
    )


def get_entry(entry_id):
    """番号から気持ちを1つ取り出す。なければ404"""
    return db.get_or_404(Entry, entry_id)


def update_entry(entry, mood, note):
    """気持ちを書きかえる。
    取り出したものの中身を変えて commit すれば保存される
    (JPAで、取り出したEntityの値を変えると保存されるのと同じ)"""
    entry.mood = mood
    entry.note = note
    db.session.commit()


def delete_entry(entry):
    """気持ちを削除する"""
    db.session.delete(entry)
    db.session.commit()


# ===== 教え =====

def get_all_teachings():
    """教えを全部、登録した順に返す"""
    return Teaching.query.order_by(Teaching.id).all()


def get_teachings_by_group(mood_group):
    """指定したグループ(例:不安)の教えだけを返す"""
    return Teaching.query.filter_by(mood_group=mood_group).all()


def get_teaching_names(exclude_id=None):
    """教えの名前の集まりを返す(同じ名前を二重に登録しないチェックに使う)。
    exclude_id:編集中の教え。自分自身の名前は「かぶり」に数えないため"""
    return {t.name for t in Teaching.query.all() if t.id != exclude_id}


def get_teaching(teaching_id):
    """番号から教えを1つ取り出す。なければ404"""
    return db.get_or_404(Teaching, teaching_id)


def add_teaching(form):
    """教えを1つ保存する(form は入力された値の辞書)"""
    db.session.add(Teaching(
        name=form["name"],
        reading=form["reading"],
        message=form["message"],
        mood_group=form["mood_group"],
        kind=form["kind"],
        source=form["source"],
        moods=",".join(form["moods"]),   # リスト → "悲しい,さみしい" のような1つの文字にする
    ))
    db.session.commit()


def update_teaching(teaching, form):
    """教えを書きかえる(form は入力された値の辞書)"""
    teaching.name = form["name"]
    teaching.reading = form["reading"]
    teaching.message = form["message"]
    teaching.mood_group = form["mood_group"]
    teaching.kind = form["kind"]
    teaching.source = form["source"]
    teaching.moods = ",".join(form["moods"])
    db.session.commit()


def delete_teaching(teaching):
    """教えを削除する"""
    db.session.delete(teaching)
    db.session.commit()


# ===== 助言 =====

def add_advice(teaching_id, mood_group):
    """もらった助言を記録して、その記録を返す(画面の移動先の番号に使う)"""
    advice = Advice(teaching_id=teaching_id, mood_group=mood_group)
    db.session.add(advice)
    db.session.commit()
    return advice


def get_advice(advice_id):
    """番号から助言の記録を取り出す。なければ「ページが見つかりません(404)」にする"""
    return db.get_or_404(Advice, advice_id)


# ===== きろく =====

def get_all_entries():
    """気持ちを全部、古い順に返す"""
    return Entry.query.order_by(Entry.created_at).all()


def get_all_resets():
    """リセットの記録を全部、古い順に返す"""
    return Reset.query.order_by(Reset.reset_at).all()


def get_all_advices():
    """もらった助言を全部、古い順に返す"""
    return Advice.query.order_by(Advice.created_at).all()
