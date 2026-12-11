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