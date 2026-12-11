# テーブルの形を決めるファイル(JavaのEntityクラスと同じ役割)
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

# データベースを操作するための本体
# 教科書では SQLAlchemy(app) と書いているが、ファイルを分けるので
# ここでは作るだけにして、app.py で Flask とつなぐ
db = SQLAlchemy()


class Entry(db.Model):
    """気持ち(entries テーブル)"""
    __tablename__ = "entries"

    # 番号(自動で 1, 2, 3...)。Javaの @Id @GeneratedValue と同じ
    id = db.Column(db.Integer, primary_key=True)
    # 選んだ気持ち(例:そわそわ)。nullable=False は「空ではいけない」
    mood = db.Column(db.String(20), nullable=False)
    # ひとこと(なくてもよいので、空の文字 "" を初期値にする)
    note = db.Column(db.String(200), nullable=False, default="")
    # 置いた日時。default=datetime.now で、保存したときの日時が自動で入る
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


class Reset(db.Model):
    """リセットした記録(resets テーブル)
    リセットしても気持ちは消さず、「いつリセットしたか」だけを残す(設計書で決めたこと)"""
    __tablename__ = "resets"

    id = db.Column(db.Integer, primary_key=True)
    reset_at = db.Column(db.DateTime, nullable=False, default=datetime.now)