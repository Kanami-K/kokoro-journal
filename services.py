# アプリのルールをまとめたファイル(JavaのServiceと同じ役割)
# データベースは使わず、「渡されたものから答えを出す」だけにしている
# → 自動テストで確かめやすい
import random
from collections import Counter

from moods import find_group, find_group_by_name, KINDS


def choose_group(moods):
    """こころのなかの気持ちのリスト(古い順)から、いちばん多いグループの名前を返す。
    同じ数のグループがあれば、いちばん新しい気持ちのグループにする。
    気持ちが1つもなければ None を返す。"""
    if not moods:
        return None

    # 気持ち → グループの名前 に変える(例:["そわそわ", "焦り"] → ["不安", "混乱"])
    group_names = [find_group(mood)["name"] for mood in moods]

    # グループごとに数える(例:{"不安": 2, "混乱": 1})
    counts = Counter(group_names)
    max_count = max(counts.values())

    # 新しい気持ちから順に見て、いちばん多い数のグループが見つかったら、それに決める
    for name in reversed(group_names):
        if counts[name] == max_count:
            return name


def pick_teaching(group_teachings, all_teachings, chooser=random.choice):
    """教えを1つ選んで返す。
    - そのグループの教えがあれば、その中からランダムに1つ
    - なければ、全部の教えの中からランダムに1つ
    - 教えが1つもなければ None
    chooser はテストのときに「いつも最初を選ぶ」関数に差しかえるためのもの"""
    if group_teachings:
        return chooser(group_teachings)
    if all_teachings:
        return chooser(all_teachings)
    return None


def validate_teaching(form):
    """教えの入力チェック。問題があればメッセージを、なければ None を返す"""
    if not form["name"]:
        return "教えの名前を入力してください。"
    if len(form["name"]) > 30:
        return "教えの名前は30文字までにしてください。"
    if not form["message"]:
        return "ことばを入力してください。"
    if len(form["message"]) > 200:
        return "ことばは200文字までにしてください。"
    if find_group_by_name(form["mood_group"]) is None:
        return "合う気持ちのグループを選んでください。"
    if form["kind"] not in KINDS:
        return "区分を選んでください。"
    if len(form["source"]) > 50:
        return "出典は50文字までにしてください。"
    return None



# ===== きろく(段階④-1で追加) =====

WEEKDAYS = "月火水木金土日"


def format_date_jp(d):
    """日付を「12月11日(金)」のような文字にする"""
    return f"{d.month}月{d.day}日({WEEKDAYS[d.weekday()]})"


def build_daily_records(entries, resets, advices):
    """気持ち・リセット・助言を、1日ごとにまとめて返す。
    - 新しい日が上(リストの先頭)
    - 1日の中は、古い順(最新が上へ)
    - 日ごとに、気持ちの数とリセットの回数も数える"""

    # 3種類の記録を、同じ形の辞書にそろえて1つのリストに入れる
    # kind で「何の記録か」を見分ける
    items = []
    for entry in entries:
        group = find_group(entry.mood)
        items.append({
            "kind": "entry",
            "at": entry.created_at,
            "id": entry.id,
            "mood": entry.mood,
            "note": entry.note,
            "group_key": group["key"] if group else "",
        })
    for reset in resets:
        items.append({"kind": "reset", "at": reset.reset_at})
    for advice in advices:
        items.append({
            "kind": "advice",
            "at": advice.created_at,
            "mood_group": advice.mood_group,
            "teaching_name": advice.teaching.name,
            "message": advice.teaching.message,
        })

    # 時刻の新しい順に並べる(reverse=True で逆順。Javaの Comparator.reversed() と同じ)
    items.sort(key=lambda item: item["at"], reverse=True)

    # 日付ごとに分ける。辞書は入れた順番を覚えているので、新しい日からから順に入る
    days = {}
    for item in items:
        d = item["at"].date()
        if d not in days:
            days[d] = {"label": format_date_jp(d), "items": [], "entry_count": 0, "reset_count": 0}
        day = days[d]
        day["items"].append(item)
        if item["kind"] == "entry":
            day["entry_count"] += 1
        elif item["kind"] == "reset":
            day["reset_count"] += 1

    # 最初から新しい順に入れているので、そのまま返せば新しい日が上になる
    return list(days.values())