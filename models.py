# テーブルの形を決めるファイル(JavaのEntityクラスと同じ役割)

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

from clock import now_jst   # 今の日本時間(12/26)

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """アカウント(users テーブル)。12/26 追加
    UserMixin:Flask-Login が「ログインしている人」として使うための決まりごと(is_authenticated など)を足してくれる"""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    # ユーザー名(ログインに使う)。unique=True:同じ名前は2人登録できない
    username = db.Column(db.String(20), nullable=False, unique=True)
    # パスワードそのものは保存しない。元に戻せない形(ハッシュ)に変えたものだけを保存する
    # → データベースを開いても、作者にもパスワードは分からない
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=now_jst)

    def set_password(self, password):
        """パスワードをハッシュに変えて保存する"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """入力されたパスワードが正しいか確かめる(ハッシュ同士をくらべる)"""
        return check_password_hash(self.password_hash, password)


class Entry(db.Model):
    """気持ち(entries テーブル)"""
    __tablename__ = "entries"

    id = db.Column(db.Integer, primary_key=True)
    mood = db.Column(db.String(20), nullable=False)
    note = db.Column(db.String(200), nullable=False, default="")
    # 気持ちの大きさ(12/28 追加)。1(ちょっと)〜10(とても強い)。前からあるきろくは、まん中の5にする
    level = db.Column(db.Integer, nullable=False, default=5)
    created_at = db.Column(db.DateTime, nullable=False, default=now_jst)
    # 誰のものか(users の id)。12/26 追加
    #   nullable=True:前から使っているデータベースには、持ち主のない古いデータがあるため(起動のときに持ち主を決める)
    #   index=True:「この人のものだけ」を探すことが多いので、探しやすくする目印(索引)をつける
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)


class Reset(db.Model):
    """リセットした記録(resets テーブル)"""
    __tablename__ = "resets"

    id = db.Column(db.Integer, primary_key=True)
    reset_at = db.Column(db.DateTime, nullable=False, default=now_jst)
    # 誰のものか(users の id)。12/26 追加
    #   nullable=True:前から使っているデータベースには、持ち主のない古いデータがあるため(起動のときに持ち主を決める)
    #   index=True:「この人のものだけ」を探すことが多いので、探しやすくする目印(索引)をつける
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)


class Teaching(db.Model):
    """教え(teachings テーブル)"""
    __tablename__ = "teachings"

    id = db.Column(db.Integer, primary_key=True)
    # 教えの名前(例:無常)
    name = db.Column(db.String(30), nullable=False)
    # 名前の読みがな(例:むじょう)。なくてもよい
    reading = db.Column(db.String(40), nullable=False, default="")
    # 自分のことばで書いた教え
    message = db.Column(db.String(200), nullable=False)
    # 合う気持ちのグループ(例:不安)
    mood_group = db.Column(db.String(10), nullable=False)
    # 区分(初期仏教 / 大乗仏教 / 密教)
    kind = db.Column(db.String(10), nullable=False)
    # 出典(なくてもよい)
    source = db.Column(db.String(50), nullable=False, default="")
    # 特に合う気持ち(例:"悲しい,寂しい")。カンマで区切って1つの文字にして保存する
    # ほかのグループの気持ちも入れられる(例:少欲知足 → 疲れた・焦り・感謝)
    # 空のときは「グループ全体の教え」として、そのグループのどの気持ちにも出る
    moods = db.Column(db.String(100), nullable=False, default="")
    # 誰の教えか(12/28 追加)。空(None)=みんなの教え(seed.py の原本)/ 番号あり=その人が登録した「自分の教え」
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)

    @property
    def is_mine(self):
        """自分の教え(だれかが登録した教え)なら True"""
        return self.user_id is not None

    @property
    def mood_list(self):
        """合う気持ちを、リストにして返す(例:["悲しい", "寂しい"])。
        @property をつけると、teaching.mood_list のように()なしで使える(Javaのgetterのようなもの)"""
        return [mood for mood in self.moods.split(",") if mood]


class Advice(db.Model):
    """もらった助言(advices テーブル)"""
    __tablename__ = "advices"

    id = db.Column(db.Integer, primary_key=True)
    # どの教えか(teachings の id)。Javaの @ManyToOne の外部キーと同じ
    teaching_id = db.Column(db.Integer, db.ForeignKey("teachings.id"), nullable=False)
    # 助言をもらったとき、いちばん多かった気持ちのグループ
    mood_group = db.Column(db.String(10), nullable=False)
    # いちばん重かった気持ちと、その重さ(12/28 追加)。それより前の助言は、空と0
    mood = db.Column(db.String(20), nullable=False, default="")
    weight = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=now_jst)
    # 誰のものか(users の id)。12/26 追加
    #   nullable=True:前から使っているデータベースには、持ち主のない古いデータがあるため(起動のときに持ち主を決める)
    #   index=True:「この人のものだけ」を探すことが多いので、探しやすくする目印(索引)をつける
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)

    # advice.teaching で、つながっている教えを取り出せるようにする
    teaching = db.relationship("Teaching")
