# データの読み書きをまとめたファイル(JavaのRepositoryと同じ役割)

from sqlalchemy import inspect, text

from models import db, User, Entry, Reset, Teaching, Advice
from moods import MOOD_RENAMES, GROUP_RENAMES, find_group
from clock import now_jst   # 今の日本時間(12/26)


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


# 「誰のものか(user_id)」の列を足すテーブル(12/26。12/28 teachings も追加)
OWNED_TABLES = ["entries", "resets", "advices", "teachings"]
# 持ち主のない古いデータを、最初のアカウントのものにするテーブル
#   teachings は入れない(持ち主のない教え = みんなの教え なので、そのままにする)
ORPHAN_TABLES = ["entries", "resets", "advices"]


def add_column_if_missing(table, column, definition):
    """テーブルに列がなければ、足す(12/28)。何回実行しても大丈夫(列があれば何もしない)。
    definition:列の型と初めの値(例:"INTEGER NOT NULL DEFAULT 5")"""
    columns = [c["name"] for c in inspect(db.engine).get_columns(table)]
    if column not in columns:
        db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}"))
        db.session.commit()


def ensure_level_columns():
    """気持ちの大きさのための列を足す(12/28)。
    entries.level:気持ちの大きさ。前からあるきろくは、まん中の5にする
    advices.mood / advices.weight:助言のときに、いちばん重かった気持ちとその重さ"""
    add_column_if_missing("entries", "level", "INTEGER NOT NULL DEFAULT 5")
    add_column_if_missing("advices", "mood", "VARCHAR(20) NOT NULL DEFAULT ''")
    add_column_if_missing("advices", "weight", "INTEGER NOT NULL DEFAULT 0")


def ensure_owner_columns():
    """気持ち・リセット・助言のテーブルに「誰のものか(user_id)」の列がなければ、足す(12/26)。
    何回実行しても大丈夫なように、列があるかを先に確かめる(サーバーでは起動のたびに実行されるため)"""
    for table in OWNED_TABLES:
        columns = [column["name"] for column in inspect(db.engine).get_columns(table)]
        if "user_id" not in columns:
            db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER REFERENCES users(id)"))
        # 探しやすくする目印(索引)。IF NOT EXISTS:もうあれば何もしない
        db.session.execute(text(f"CREATE INDEX IF NOT EXISTS ix_{table}_user_id ON {table} (user_id)"))
    db.session.commit()


def give_orphans_to_first_user():
    """持ち主のない古いデータ(ログイン機能を作る前のデータ)を、最初に登録したアカウントのものにする(12/26)。
    アカウントがまだ1つもなければ、何もしない(最初のアカウントができたら、そのときにする)。
    サーバーのデータベースは新しく作るので、持ち主のないデータはなく、ここでは何も起きない"""
    first_user = User.query.order_by(User.id).first()
    if first_user is None:
        return
    for table in ORPHAN_TABLES:
        db.session.execute(
            text(f"UPDATE {table} SET user_id = :user_id WHERE user_id IS NULL"),
            {"user_id": first_user.id},
        )
    db.session.commit()


def rename_old_moods():
    """名前を変えた気持ち(こわい→怖い など)を、データベースの中でも新しい名前に書きかえる(12/28)。
    何回実行しても大丈夫(古い名前がなくなれば、何も変わらない)。
    みんなの教えは seed.py の原本合わせで直るので、ここでは「自分の教え」だけを直す"""
    for old, new in MOOD_RENAMES.items():
        Entry.query.filter_by(mood=old).update({"mood": new})
    for old, new in GROUP_RENAMES.items():
        Advice.query.filter_by(mood_group=old).update({"mood_group": new})

    # 自分の教え:合う気持ちは "悲しい,さみしい" のように1つの文字なので、1つずつ取り出して直す
    for teaching in Teaching.query.filter(Teaching.user_id.isnot(None)).all():
        new_moods = [MOOD_RENAMES.get(mood, mood) for mood in teaching.mood_list]
        if new_moods != teaching.mood_list:
            teaching.moods = ",".join(new_moods)
        # グループの名前が今の一覧にないとき(例:おだやか)は、最初の気持ちのグループにする
        first_group = find_group(new_moods[0]) if new_moods else None
        if teaching.mood_group in GROUP_RENAMES and first_group:
            teaching.mood_group = first_group["name"]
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
# 12/26 どの関数も user_id(ログインしている人の番号)を受け取り、その人のものだけを扱うようにした

def add_entry(user_id, mood, note, level):
    """気持ちを1つ保存する(level:気持ちの大きさ 1〜10)"""
    db.session.add(Entry(user_id=user_id, mood=mood, note=note, level=level))
    db.session.commit()


def add_reset(user_id):
    """リセットした記録を1つ保存する"""
    db.session.add(Reset(user_id=user_id))
    db.session.commit()


def get_heart_entries(user_id):
    """こころのなか に表示する気持ち(今日の、最後のリセットより後)を、古い順に返す"""
    now = now_jst()   # サーバーの時計ではなく、日本時間で「今日」を決める
    start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    last_reset = (
        Reset.query
        .filter(Reset.user_id == user_id, Reset.reset_at >= start_of_today)
        .order_by(Reset.reset_at.desc())
        .first()
    )
    since = start_of_today if last_reset is None else last_reset.reset_at

    return (
        Entry.query
        .filter(Entry.user_id == user_id, Entry.created_at >= since)
        .order_by(Entry.created_at)
        .all()
    )


def get_entry(entry_id, user_id):
    """番号から気持ちを1つ取り出す。なければ404。
    ほかの人の気持ちの番号をURLに打っても、「見つかりません(404)」になる(番号と持ち主の両方が合うものだけ探すため)"""
    return Entry.query.filter_by(id=entry_id, user_id=user_id).first_or_404()


def update_entry(entry, mood, note, level):
    """気持ちを書きかえる。
    取り出したものの中身を変えて commit すれば保存される
    (JPAで、取り出したEntityの値を変えると保存されるのと同じ)"""
    entry.mood = mood
    entry.note = note
    entry.level = level
    db.session.commit()


def delete_entry(entry):
    """気持ちを削除する"""
    db.session.delete(entry)
    db.session.commit()


def delete_session(user_id, entry_ids, advice_ids):
    """きろくの「1回分」(気持ちと助言)を、まとめて消す(12/28)。
    送られてきた番号のうち、その人のものだけを消す(ほかの人の番号がまざっていても、消さない)"""
    if entry_ids:
        Entry.query.filter(Entry.user_id == user_id, Entry.id.in_(entry_ids)).delete(synchronize_session=False)
    if advice_ids:
        Advice.query.filter(Advice.user_id == user_id, Advice.id.in_(advice_ids)).delete(synchronize_session=False)
    db.session.commit()


def delete_heart_mood(user_id, mood):
    """こころのなかにある、その気持ちを全部消す(12/28)。
    同じ気持ちは1つの泡にまとめて見せるので、泡の × を押したら、まとめた分を全部消す"""
    for entry in get_heart_entries(user_id):
        if entry.mood == mood:
            db.session.delete(entry)
    db.session.commit()


# ===== 教え =====
# 12/28 みんなの教え(user_id が空)と、自分の教え(user_id がその人)に分けた

def get_shared_teachings():
    """みんなの教えを、登録した順に返す"""
    return Teaching.query.filter(Teaching.user_id.is_(None)).order_by(Teaching.id).all()


def get_my_teachings(user_id):
    """その人の「自分の教え」を、登録した順に返す"""
    return Teaching.query.filter_by(user_id=user_id).order_by(Teaching.id).all()


def get_usable_teachings(user_id):
    """助言の候補になる教え(みんなの教え + その人の自分の教え)を返す"""
    return (
        Teaching.query
        .filter(db.or_(Teaching.user_id.is_(None), Teaching.user_id == user_id))
        .order_by(Teaching.id)
        .all()
    )


def get_usable_teachings_by_group(mood_group, user_id):
    """助言の候補になる教えのうち、指定したグループ(例:不安)のものだけを返す"""
    return [t for t in get_usable_teachings(user_id) if t.mood_group == mood_group]


def get_my_teaching_names(user_id, exclude_id=None):
    """その人の自分の教えの名前の集まりを返す(同じ名前を二重に登録しないチェックに使う)。
    exclude_id:編集中の教え。自分自身の名前は「かぶり」に数えないため"""
    return {t.name for t in get_my_teachings(user_id) if t.id != exclude_id}


def get_my_teaching(teaching_id, user_id):
    """番号から、その人の自分の教えを1つ取り出す。
    みんなの教えや、ほかの人の教えの番号なら、404(見つかりません)にする"""
    return Teaching.query.filter_by(id=teaching_id, user_id=user_id).first_or_404()


def add_my_teaching(user_id, form):
    """自分の教えを1つ保存する(form は入力された値の辞書)"""
    db.session.add(Teaching(
        user_id=user_id,
        name=form["name"],
        reading=form["reading"],
        message=form["message"],
        mood_group=form["mood_group"],
        kind=form["kind"],
        source=form["source"],
        moods=",".join(form["moods"]),   # リスト → "悲しい,寂しい" のような1つの文字にする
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
    """教えを削除する(その教えが出た助言のきろくは「(削除した教え)」と表示される)"""
    db.session.delete(teaching)
    db.session.commit()


# ===== 助言 =====

def add_advice(user_id, teaching_id, mood_group, mood="", weight=0):
    """もらった助言を記録して、その記録を返す(画面の移動先の番号に使う)。
    mood・weight:いちばん重かった気持ちと、その重さ(12/28 追加)"""
    advice = Advice(user_id=user_id, teaching_id=teaching_id, mood_group=mood_group, mood=mood, weight=weight)
    db.session.add(advice)
    db.session.commit()
    return advice


def get_advice(advice_id, user_id):
    """番号から助言の記録を取り出す。なければ「ページが見つかりません(404)」にする。
    ほかの人の助言の番号をURLに打っても、404になる"""
    return Advice.query.filter_by(id=advice_id, user_id=user_id).first_or_404()


# ===== きろく =====

def get_all_entries(user_id):
    """その人の気持ちを全部、古い順に返す"""
    return Entry.query.filter_by(user_id=user_id).order_by(Entry.created_at).all()


def get_all_resets(user_id):
    """その人のリセットの記録を全部、古い順に返す"""
    return Reset.query.filter_by(user_id=user_id).order_by(Reset.reset_at).all()


def get_all_advices(user_id):
    """その人がもらった助言を全部、古い順に返す"""
    return Advice.query.filter_by(user_id=user_id).order_by(Advice.created_at).all()
