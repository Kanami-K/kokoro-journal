# アプリのルールをまとめたファイル(JavaのServiceと同じ役割)
# データベースは使わず、「渡されたものから答えを出す」だけにしている
# → 自動テストで確かめやすい
import math
import random
import re

from moods import find_group, find_group_by_name, KINDS, MY_KINDS

WEEKDAYS = "月火水木金土日"


# ===== アカウント(12/26 追加)=====

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]{3,20}")   # 半角の英数字と _ だけ、3〜20文字
PASSWORD_MIN = 8
PASSWORD_MAX = 64


def validate_registration(username, password, password_again, agreed, name_taken):
    """新規登録の入力をチェックする。問題があればエラーの文、なければ None を返す。
    name_taken:そのユーザー名が、もう使われているか(True / False)"""
    if not username:
        return "ユーザー名を入力してください。"
    # fullmatch:文字全体がルールに合っているか
    if not USERNAME_PATTERN.fullmatch(username):
        return "ユーザー名は、半角の英数字と _ で、3〜20文字にしてください。"
    if name_taken:
        return "そのユーザー名は、もう使われています。"
    if len(password) < PASSWORD_MIN:
        return f"パスワードは{PASSWORD_MIN}文字以上にしてください。"
    if len(password) > PASSWORD_MAX:
        return f"パスワードは{PASSWORD_MAX}文字以内にしてください。"
    if password != password_again:
        return "パスワードが、もう一度のほうと合っていません。"
    if not agreed:
        return "プライバシーについてを読んで、チェックを入れてください。"
    return None


# ===== こころのなか =====

# 気持ちの大きさ(12/28 追加)。1(ちょっと)〜10(とても強い)。選ばなかったときは、まん中の5
LEVEL_MIN = 1
LEVEL_MAX = 10
DEFAULT_LEVEL = 5

# 泡の大きさ(直径 px)。大きさの合計が増えるほど大きくなるが、増え方はだんだんゆるやかにして、上限で止める
BUBBLE_BASE = 54      # 泡のいちばん小さい大きさの目安
BUBBLE_GROW = 16      # 合計が増えたときの大きくなり方
BUBBLE_MAX = 150      # これより大きくはしない


def heart_size_class(count):
    """泡の数に合わせて、こころのなかのクラス名を返す。
    泡が多いときは、泡のすき間をせまくして、はみ出して見えなくならないようにする"""
    if count > 14:
        return "heart-crowded"   # とても多い
    if count > 8:
        return "heart-many"      # 多い
    return ""                    # ふつう


def merge_heart(entries):
    """こころのなかの気持ち(古い順)を、同じ気持ちごとに1つにまとめる(12/28)。
    entries:気持ちのリスト(それぞれ mood・level・id を持つ)
    返すもの:まとめた気持ちのリスト。初めて置いた順。
      それぞれ {"mood": 気持ち, "total": 大きさの合計, "count": 置いた回数, "entry_ids": 番号のリスト, "order": 初めて置いた順番}
    例:不安3 → イライラ6 → 不安5 なら、[不安(合計8・2回), イライラ(合計6・1回)]"""
    merged = {}
    for order, entry in enumerate(entries):
        if entry.mood not in merged:
            merged[entry.mood] = {"mood": entry.mood, "total": 0, "count": 0, "entry_ids": [], "order": order}
        item = merged[entry.mood]
        item["total"] += entry.level
        item["count"] += 1
        item["entry_ids"].append(entry.id)
    # 辞書は入れた順を覚えているので、そのままリストにすると「初めて置いた順」になる
    return list(merged.values())


def choose_heaviest(merged):
    """まとめた気持ちの中から、いちばん重い(大きさの合計が大きい)気持ちを返す(12/28)。
    同じ重さなら、初めに置いた方(心に先に浮かんだ方)。何もなければ None"""
    if not merged:
        return None
    # max は、同じ値のときは先に出てきた方を返す。merged は初めて置いた順なので、初めに置いた方になる
    return max(merged, key=lambda item: item["total"])


def bubble_diameter(total, bubble_count):
    """泡の直径(px)を返す(12/28)。
    - 大きさの合計が増えるほど大きく。ただし √(ルート)を使って、増え方をゆるやかにする
      (合計1 → 70px、8 → 99px、30 → 141px くらい)
    - BUBBLE_MAX で止める
    - 泡の数が多いときは、全体を少し小さくして、こころのなかに収める"""
    size = min(BUBBLE_BASE + BUBBLE_GROW * math.sqrt(total), BUBBLE_MAX)
    if bubble_count > 10:
        size *= 0.62
    elif bubble_count > 6:
        size *= 0.8
    return round(size)


def bubble_font_size(diameter):
    """泡の中の文字の大きさ(px)。泡が小さいときは文字も小さく(11〜16px)"""
    return max(11, min(16, round(diameter / 6)))


def heart_ratios(merged):
    """「こころの中の気持ちの割合」のグラフに出すものを返す(12/28)。
    重い順(同じ重さなら初めに置いた順)に、{"mood", "total", "percent"} のリスト。
    percent は、全部の合計を100としたときの割合(整数)"""
    grand_total = sum(item["total"] for item in merged)
    if grand_total == 0:
        return []
    # sorted も、同じ値のときは元の順番(初めて置いた順)のままにしてくれる
    rows = sorted(merged, key=lambda item: item["total"], reverse=True)
    return [
        {"mood": item["mood"], "total": item["total"], "percent": round(item["total"] * 100 / grand_total)}
        for item in rows
    ]


# ===== 助言 =====

def pick_teaching(group_teachings, all_teachings, mood=None, chooser=random.choice, exclude_id=None):
    """教えを1つ選んで返す。近いものから順に探す。
    1. 全部の教えの中で、その気持ち(mood)に合う教え(例:「悲しい」→ 芥子の実)
       12/18 から、教えはグループをこえて合う気持ちを持てる(例:少欲知足 → 疲れた・焦り・感謝 など)
       そのため、ここはグループにしぼらず、全部の教えから探す
    2. なければ、そのグループの教え全部
    3. グループの教えが1つもなければ、全部の教え
    - 教えが1つもなければ None
    - exclude_id があれば、その教えはなるべく選ばない(「ほかの教えも見る」で同じものが出ないように)。
      気持ちに合う教えが今の教えしかないときは、グループの教えから選ぶ。
      それでも今の教えしかないときは、それを選ぶ
    chooser はテストのときに「いつも最初を選ぶ」関数に差しかえるためのもの"""
    matched = [t for t in all_teachings if mood in t.mood_list] if mood else []
    steps = [matched, group_teachings if group_teachings else all_teachings]   # 1 → 2(または3)の順に探す

    # 今の教えを除いて、近い順に探す
    for candidates in steps:
        others = [t for t in candidates if t.id != exclude_id]
        if others:
            return chooser(others)

    # 今の教えしか残っていなければ、それを選ぶ(何も出ないよりよいため)
    for candidates in steps:
        if candidates:
            return chooser(candidates)
    return None


# ===== 入力チェック =====

def validate_entry(mood, note, level=DEFAULT_LEVEL):
    """気持ちの入力チェック。「置くとき」と「編集するとき」の両方で使う。
    問題があればメッセージを、なければ None を返す。
    level:気持ちの大きさ(12/28 追加)。1〜10の整数でなければエラー"""
    if find_group(mood) is None:
        return "気持ちをひとつ選んでください。"
    if not isinstance(level, int) or not LEVEL_MIN <= level <= LEVEL_MAX:
        return f"大きさは{LEVEL_MIN}〜{LEVEL_MAX}から選んでください。"
    if len(note) > 200:
        return "ひとことは200文字までにしてください。"
    return None


def validate_teaching(form, other_names=(), kinds=KINDS, need_moods=False):
    """教えの入力チェック。問題があればメッセージを、なければ None を返す。
    other_names:ほかの教えの名前(同じ名前を二重に登録しないため)
    kinds:選んでよい区分 / need_moods:合う気持ちを1つ以上選ぶ必要があるか(自分の教えのとき True)"""
    if not form["name"]:
        return "教えの名前を入力してください。"
    if len(form["name"]) > 30:
        return "教えの名前は30文字までにしてください。"
    if form["name"] in other_names:
        return f"「{form['name']}」という名前の教えは、もうあります。"
    if len(form["reading"]) > 40:
        return "読みがなは40文字までにしてください。"
    if not form["message"]:
        return "ことばを入力してください。"
    if len(form["message"]) > 200:
        return "ことばは200文字までにしてください。"
    if need_moods and not form["moods"]:
        return "合う気持ちを1つ以上選んでください。"
    if find_group_by_name(form["mood_group"]) is None:
        return "合う気持ちのグループを選んでください。"
    if form["kind"] not in kinds:
        return "区分を選んでください。"
    if len(form["source"]) > 50:
        return "出典は50文字までにしてください。"
    # 合う気持ちは、どのグループの気持ちでも選べる(12/18 から)。21種類の中にあるものだけOK
    for mood in form["moods"]:
        if find_group(mood) is None:
            return "合う気持ちは、一覧の中から選んでください。"
    return None


def validate_my_teaching(form, other_names=()):
    """自分の教えの入力チェック(12/28)。
    みんなの教えとのちがい:区分に「その他」も選べる / 合う気持ちは1つ以上必要"""
    return validate_teaching(form, other_names, kinds=MY_KINDS, need_moods=True)


# ===== きろく =====

def format_date_jp(d):
    """日付を「12月11日(金)」のような文字にする"""
    return f"{d.month}月{d.day}日({WEEKDAYS[d.weekday()]})"


def format_time_range(start, end):
    """時刻を「13:48〜13:52」のような文字にする。同じ分なら「13:56」だけにする"""
    start_text = start.strftime("%H:%M")
    end_text = end.strftime("%H:%M")
    if start_text == end_text:
        return start_text
    return f"{start_text}〜{end_text}"


def build_daily_records(entries, resets, advices):
    """気持ち・リセット・助言を、1日ごとにまとめて返す。
    - 新しい日が上(リストの先頭)
    - 1日の中は arrange_day_items のルールで並べる(1回分ずつ、最新が上)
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
            "level": entry.level,   # 気持ちの大きさ(12/28)
            "group_key": group["key"] if group else "",
        })
    for reset in resets:
        items.append({"kind": "reset", "at": reset.reset_at})
    for advice in advices:
        teaching = advice.teaching   # 教えが削除されていると None になる
        items.append({
            "kind": "advice",
            "id": advice.id,           # 「この回をまとめて削除」で使う(12/28)
            "at": advice.created_at,
            "mood_group": advice.mood_group,
            "mood": advice.mood,       # いちばん重かった気持ち(12/28。それより前の助言は空)
            "weight": advice.weight,   # その重さ
            "teaching_name": teaching.name if teaching else "(削除した教え)",
            "teaching_reading": teaching.reading if teaching else "",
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
    - 「1回分」= 続けて置いた気持ちと、そのあとにもらった助言。これを1つのまとまり(session)にする
    - 助言のあとに新しい気持ちを置いたら、そこから次の1回分
    - リセットは、それだけで1つの区切りにする
    - まとまりは新しい順。まとまりの中は、気持ち(新しい順)を1行に並べ、その下に助言(新しい順)"""
    chunks = []                                  # まとまりのリスト(古い順)
    current = {"entries": [], "advices": []}     # 今作っているまとまり

    for item in day_items:
        if item["kind"] == "entry":
            # 助言をもらったあとに新しい気持ちが来たら、今のまとまりを閉じて、次のまとまりへ
            if current["advices"]:
                chunks.append(current)
                current = {"entries": [], "advices": []}
            current["entries"].append(item)

        elif item["kind"] == "advice":
            # 助言は、今のまとまりに入れる(続けてもらった助言も、同じまとまりに入る)
            current["advices"].append(item)

        else:
            # リセット:今のまとまりを閉じて、リセットだけの区切りを入れる
            if current["entries"] or current["advices"]:
                chunks.append(current)
            chunks.append({"reset": item})
            current = {"entries": [], "advices": []}

    if current["entries"] or current["advices"]:
        chunks.append(current)

    # 新しいまとまりから順に、画面に出す形にする
    arranged = []
    for chunk in reversed(chunks):
        if "reset" in chunk:
            arranged.append(chunk["reset"])
        else:
            arranged.append(make_session(chunk))
    return arranged


def make_session(chunk):
    """まとまり(気持ちと助言)を、画面に出す「1回分」の形にする"""
    # 時刻の幅は、気持ちの時刻で決める(気持ちが削除されて助言だけ残ったときは、助言の時刻)
    timed = chunk["entries"] if chunk["entries"] else chunk["advices"]
    return {
        "kind": "session",
        "time_label": format_time_range(timed[0]["at"], timed[-1]["at"]),
        "entries": list(reversed(chunk["entries"])),   # 新しい順
        "advices": list(reversed(chunk["advices"])),   # 新しい順
        # 「この回をまとめて削除」で送る番号(12/28)
        "entry_ids": [e["id"] for e in chunk["entries"]],
        "advice_ids": [a["id"] for a in chunk["advices"]],
    }
