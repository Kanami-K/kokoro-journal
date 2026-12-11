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
    - 1日の中は arrange_day_items のルールで並べる(最新が上、助言は気持ちの下)
    - 日ごとに、気持ちの数とリセットの回数も数える"""

    # 3種類の記録を、同じ形の辞書にそろえて1つのリストに入れる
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
        teaching = advice.teaching  # 教えが削除されていると None になる
        items.append({
            "kind": "advice",
            "at": advice.created_at,
            "mood_group": advice.mood_group,
            "teaching_name": teaching.name if teaching else "(削除した教え)",
            "message": teaching.message if teaching else "",
        })

    # まず、起きた順番(古い順)に並べる。まとまりを作るには、起きた順に見ていく必要があるため
    items.sort(key=lambda item: item["at"])

    # 日付ごとに分ける(古い日から順に入る)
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

    # 1日ずつ、画面に出す順番に並べかえる
    for day in days.values():
        day["items"] = arrange_day_items(day["items"])

    # 新しい日が上に来るように、逆の順番にして返す
    return list(reversed(list(days.values())))


def arrange_day_items(day_items):
    """1日の記録(古い順)を、画面に出す順番に並べかえる。
    - 気持ちと、そのあとにもらった助言を1つのまとまりにする
    - 助言のあとに新しい気持ちを置いたら、そこから次のまとまり
    - リセットは、それだけで1つの区切りにする
    - まとまりは新しい順。まとまりの中は、気持ち(新しい順)の下に助言(新しい順)
    - 同じ「時:分」に続けて置いた気持ちは、1行(entry_group)にまとめる"""
    chunks = []
    current = {"entries": [], "advices": []}

    for item in day_items:
        if item["kind"] == "entry":
            if current["advices"]:
                chunks.append(current)
                current = {"entries": [], "advices": []}
            current["entries"].append(item)
        elif item["kind"] == "advice":
            current["advices"].append(item)
        else:
            if current["entries"] or current["advices"]:
                chunks.append(current)
            chunks.append({"reset": item})
            current = {"entries": [], "advices": []}

    if current["entries"] or current["advices"]:
        chunks.append(current)

    arranged = []
    for chunk in reversed(chunks):
        if "reset" in chunk:
            arranged.append(chunk["reset"])
        else:
            # 気持ち(新しい順)を、同じ時刻ごとに1行にまとめてから入れる
            newest_first = list(reversed(chunk["entries"]))
            arranged.extend(group_entries_by_minute(newest_first))
            arranged.extend(reversed(chunk["advices"]))
    return arranged


def group_entries_by_minute(entries):
    """並んでいる気持ちのうち、同じ「時:分」のものを1つの行(entry_group)にまとめる。
    例:11:19 そわそわ / 11:19 こわい / 11:19 不安 → 11:19 [そわそわ, こわい, 不安]"""
    groups = []
    for entry in entries:
        minute = entry["at"].strftime("%H:%M")
        # 1つ前の行と同じ時刻なら、その行に足す
        if groups and groups[-1]["minute"] == minute:
            groups[-1]["entries"].append(entry)
        else:
            groups.append({
                "kind": "entry_group",
                "at": entry["at"],
                "minute": minute,
                "entries": [entry],
            })
    return groups


# ===== 気持ちの入力チェック(段階④-2で追加) =====

def validate_entry(mood, note):
    """気持ちの入力チェック。「置くとき」と「編集するとき」の両方で使う。
    問題があればメッセージを、なければ None を返す"""
    if find_group(mood) is None:
        return "気持ちをひとつ選んでください。"
    if len(note) > 200:
        return "ひとことは200文字までにしてください。"
    return None