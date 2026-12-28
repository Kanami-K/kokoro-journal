# アプリのルールをまとめたファイル(JavaのServiceと同じ役割)
# データベースは使わず、「渡されたものから答えを出す」だけにしている
# → 自動テストで確かめやすい
import random
import re
from collections import Counter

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

def heart_size_class(count):
    """泡の数に合わせて、こころのなかのクラス名を返す。
    泡が多いときは小さくして、はみ出して見えなくならないようにする"""
    if count > 14:
        return "heart-crowded"   # とても多い:いちばん小さく
    if count > 8:
        return "heart-many"      # 多い:少し小さく
    return ""                    # ふつう


# ===== 助言 =====

def choose_group(moods):
    """こころのなかの気持ちのリスト(古い順)から、いちばん多いグループの名前を返す。
    同じ数のグループがあれば、いちばん新しい気持ちのグループにする。
    気持ちが1つもなければ None を返す。"""
    # 気持ち → グループの名前 に変える。一覧にない気持ちは数えない(エラーにしない)
    group_names = []
    for mood in moods:
        group = find_group(mood)
        if group is not None:
            group_names.append(group["name"])

    if not group_names:
        return None

    counts = Counter(group_names)
    max_count = max(counts.values())

    # 新しい気持ちから順に見て、いちばん多い数のグループが見つかったら、それに決める
    for name in reversed(group_names):
        if counts[name] == max_count:
            return name


def choose_mood(moods, group_name):
    """こころのなかの気持ちのリスト(古い順)から、決まったグループの中で、いちばん多い気持ちを返す。
    同じ数の気持ちがあれば、いちばん新しい気持ちにする(choose_group と同じルール)。
    例:["悲しい", "くやしい", "さみしい", "悲しい"] と "悲しみ" → "悲しい"
    そのグループの気持ちが1つもなければ None を返す。"""
    group = find_group_by_name(group_name)
    if group is None:
        return None

    in_group = [mood for mood in moods if mood in group["moods"]]
    if not in_group:
        return None

    counts = Counter(in_group)
    max_count = max(counts.values())
    for mood in reversed(in_group):
        if counts[mood] == max_count:
            return mood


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

def validate_entry(mood, note):
    """気持ちの入力チェック。「置くとき」と「編集するとき」の両方で使う。
    問題があればメッセージを、なければ None を返す"""
    if find_group(mood) is None:
        return "気持ちをひとつ選んでください。"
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
            "group_key": group["key"] if group else "",
        })
    for reset in resets:
        items.append({"kind": "reset", "at": reset.reset_at})
    for advice in advices:
        teaching = advice.teaching   # 教えが削除されていると None になる
        items.append({
            "kind": "advice",
            "at": advice.created_at,
            "mood_group": advice.mood_group,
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
    }
