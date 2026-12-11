# テーブルの形を決めるファイル(JavaのEntityクラスと同じ役割)
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Entry(db.Model):
    """気持ち(entries テーブル)"""
    __tablename__ = "entries"

    id = db.Column(db.Integer, primary_key=True)
    mood = db.Column(db.String(20), nullable=False)
    note = db.Column(db.String(200), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


class Reset(db.Model):
    """リセットした記録(resets テーブル)"""
    __tablename__ = "resets"

    id = db.Column(db.Integer, primary_key=True)
    reset_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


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


class Advice(db.Model):
    """もらった助言(advices テーブル)"""
    __tablename__ = "advices"

    id = db.Column(db.Integer, primary_key=True)
    # どの教えか(teachings の id)。Javaの @ManyToOne の外部キーと同じ
    teaching_id = db.Column(db.Integer, db.ForeignKey("teachings.id"), nullable=False)
    # 助言をもらったとき、いちばん多かった気持ちのグループ
    mood_group = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    # advice.teaching で、つながっている教えを取り出せるようにする
    teaching = db.relationship("Teaching")
