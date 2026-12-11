# データの読み書きをまとめたファイル(JavaのRepositoryと同じ役割)
from datetime import datetime

from models import db, Entry, Reset


def add_entry(mood, note):
    """気持ちを1つ保存する"""
    entry = Entry(mood=mood, note=note)
    db.session.add(entry)    # 保存する予定に入れる
    db.session.commit()      # 本当に保存する(確定)


def add_reset():
    """リセットした記録を1つ保存する"""
    db.session.add(Reset())
    db.session.commit()


def get_heart_entries():
    """こころのなか に表示する気持ちを取り出す。
    「今日の、最後のリセットより後」の気持ちだけを、古い順に返す。"""
    now = datetime.now()
    # 今日の 0時0分
    start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # 今日リセットした記録のうち、いちばん新しいもの(なければ None)
    last_reset = (
        Reset.query
        .filter(Reset.reset_at >= start_of_today)
        .order_by(Reset.reset_at.desc())
        .first()
    )

    # どこから表示するか:リセットしていれば、その時刻から。していなければ、今日の0時から
    if last_reset is None:
        since = start_of_today
    else:
        since = last_reset.reset_at

    return (
        Entry.query
        .filter(Entry.created_at >= since)
        .order_by(Entry.created_at)
        .all()
    )