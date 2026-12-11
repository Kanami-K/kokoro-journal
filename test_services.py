# services.py の自動テスト(JavaのJUnitと同じ役割)
# 実行方法:ターミナルで  python -m pytest
# Pythonは日本語の関数名も使えるので、テストの名前を日本語にしている
from datetime import date, datetime
from types import SimpleNamespace

from services import choose_group, pick_teaching, validate_teaching, format_date_jp, build_daily_records


def first(items):
    """テスト用:ランダムだと結果が毎回変わるので、いつも最初の1つを選ぶ"""
    return items[0]


# 正しい入力の見本(テストごとに一部だけ変えて使う)
VALID_FORM = {
    "name": "無常",
    "message": "今の不安も、ずっとは続かない。",
    "mood_group": "不安",
    "kind": "初期仏教",
    "source": "",
}


# ===== choose_group(いちばん多いグループを選ぶ)=====

def test_いちばん多いグループを選ぶ():
    # 不安のグループ2つ、怒りのグループ1つ → 不安
    assert choose_group(["不安", "そわそわ", "イライラ"]) == "不安"


def test_同じ数なら新しい気持ちのグループを選ぶ():
    # 不安1つ、怒り1つ → 新しい方(怒り)
    assert choose_group(["心配", "もやもや"]) == "怒り"


def test_気持ちがないときはNone():
    assert choose_group([]) is None


# ===== pick_teaching(教えを選ぶ)=====

def test_グループの教えから選ぶ():
    assert pick_teaching(["無常"], ["無常", "二の矢"], chooser=first) == "無常"


def test_グループの教えがなければ全部から選ぶ():
    assert pick_teaching([], ["二の矢"], chooser=first) == "二の矢"


def test_教えが1つもなければNone():
    assert pick_teaching([], []) is None


# ===== validate_teaching(教えの入力チェック)=====

def test_正しい入力ならNone():
    assert validate_teaching(VALID_FORM) is None


def test_名前が空ならエラー():
    form = dict(VALID_FORM, name="")   # VALID_FORM をコピーして、name だけ変える
    assert validate_teaching(form) == "教えの名前を入力してください。"


def test_区分が一覧にないならエラー():
    form = dict(VALID_FORM, kind="その他")
    assert validate_teaching(form) == "区分を選んでください。"



# ===== きろく(段階④-1で追加)=====

def test_日付を日本語にする():
    assert format_date_jp(date(2026, 12, 24)) == "12月24日(木)"


def test_日ごとにまとめて新しい日が上():
    entries = [
        SimpleNamespace(id=1, mood="不安", note="", created_at=datetime(2026, 12, 10, 9, 0)),
        SimpleNamespace(id=2, mood="感謝", note="", created_at=datetime(2026, 12, 11, 9, 0)),
    ]
    days = build_daily_records(entries, [], [])
    assert [day["label"] for day in days] == ["12月11日(金)", "12月10日(木)"]


def test_1日の中は最新が上で助言は気持ちの下():
    teaching = SimpleNamespace(name="無常", message="今の不安も、ずっとは続かない。")
    entries = [
        SimpleNamespace(id=1, mood="不安", note="", created_at=datetime(2026, 12, 11, 9, 0)),
        SimpleNamespace(id=2, mood="心配", note="", created_at=datetime(2026, 12, 11, 13, 0)),
    ]
    resets = [SimpleNamespace(reset_at=datetime(2026, 12, 11, 10, 30))]
    advices = [SimpleNamespace(created_at=datetime(2026, 12, 11, 14, 0), mood_group="不安", teaching=teaching)]

    day = build_daily_records(entries, resets, advices)[0]

    # 13:00 心配 → その下に 14:00 の助言 → 10:30 リセット → 9:00 不安
    assert [item["kind"] for item in day["items"]] == ["entry_group", "advice", "reset", "entry_group"]
    assert day["entry_count"] == 2
    assert day["reset_count"] == 1

    def test_続けてもらった助言は同じまとまりに入る():
        teaching = SimpleNamespace(name="無常", message="今の不安も、ずっとは続かない。")
        entries = [
            SimpleNamespace(id=1, mood="不安", note="", created_at=datetime(2026, 12, 11, 9, 0)),
            SimpleNamespace(id=2, mood="疲れた", note="", created_at=datetime(2026, 12, 11, 9, 20)),
        ]
        advices = [
            SimpleNamespace(created_at=datetime(2026, 12, 11, 9, 5), mood_group="不安", teaching=teaching),
            SimpleNamespace(created_at=datetime(2026, 12, 11, 9, 10), mood_group="不安", teaching=teaching),
            SimpleNamespace(created_at=datetime(2026, 12, 11, 9, 25), mood_group="混乱", teaching=teaching),
        ]

        day = build_daily_records(entries, [], advices)[0]

        # 新しいまとまり(9:20 疲れた + 9:25 助言)が上、
        # その下に古いまとまり(9:00 不安 + 9:10 と 9:05 の助言)
        times = [item["at"].strftime("%H:%M") for item in day["items"]]
        assert times == ["09:20", "09:25", "09:00", "09:10", "09:05"]



def test_続けてもらった助言は同じまとまりに入る():
    teaching = SimpleNamespace(name="無常", message="今の不安も、ずっとは続かない。")
    entries = [
        SimpleNamespace(id=1, mood="不安", note="", created_at=datetime(2026, 12, 11, 9, 0)),
        SimpleNamespace(id=2, mood="疲れた", note="", created_at=datetime(2026, 12, 11, 9, 20)),
    ]
    advices = [
        SimpleNamespace(created_at=datetime(2026, 12, 11, 9, 5), mood_group="不安", teaching=teaching),
        SimpleNamespace(created_at=datetime(2026, 12, 11, 9, 10), mood_group="不安", teaching=teaching),
        SimpleNamespace(created_at=datetime(2026, 12, 11, 9, 25), mood_group="混乱", teaching=teaching),
    ]

    day = build_daily_records(entries, [], advices)[0]

    # 新しいまとまり(9:20 疲れた + 9:25 助言)が上、
    # その下に古いまとまり(9:00 不安 + 9:10 と 9:05 の助言)
    times = [item["at"].strftime("%H:%M") for item in day["items"]]
    assert times == ["09:20", "09:25", "09:00", "09:10", "09:05"]



# ===== 同じ時刻の気持ちを1行に(段階④-3で追加)=====

def test_同じ時刻の気持ちは1行にまとめる():
    entries = [
        SimpleNamespace(id=1, mood="不安", note="", created_at=datetime(2026, 12, 11, 11, 19, 5)),
        SimpleNamespace(id=2, mood="こわい", note="", created_at=datetime(2026, 12, 11, 11, 19, 20)),
        SimpleNamespace(id=3, mood="そわそわ", note="", created_at=datetime(2026, 12, 11, 11, 19, 40)),
        SimpleNamespace(id=4, mood="感謝", note="", created_at=datetime(2026, 12, 11, 11, 25, 0)),
    ]
    day = build_daily_records(entries, [], [])[0]

    # 11:25 の行と、11:19 の行(3つ)の2行になる
    assert [item["minute"] for item in day["items"]] == ["11:25", "11:19"]
    # 11:19 の行は、新しい順(そわそわ → こわい → 不安)
    assert [e["mood"] for e in day["items"][1]["entries"]] == ["そわそわ", "こわい", "不安"]
    # 気持ちの数は、行の数ではなく、気持ちの数で数える
    assert day["entry_count"] == 4