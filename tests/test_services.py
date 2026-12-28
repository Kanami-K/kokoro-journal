# services.py の自動テスト(JavaのJUnitと同じ役割)
# 実行方法:ターミナルで  python -m pytest
# Pythonは日本語の関数名も使えるので、テストの名前を日本語にしている
from datetime import date, datetime
from types import SimpleNamespace

from services import (
    heart_size_class,
    merge_heart,
    choose_heaviest,
    bubble_diameter,
    bubble_font_size,
    heart_ratios,
    pick_teaching,
    validate_entry,
    validate_teaching,
    format_date_jp,
    format_time_range,
    build_daily_records,
    validate_registration,
    validate_my_teaching,
)


def first(items):
    """テスト用:ランダムだと結果が毎回変わるので、いつも最初の1つを選ぶ"""
    return items[0]


def teaching(id, name="無常", reading="むじょう", message="今の不安も、ずっとは続かない。", moods=()):
    """テスト用の教えを作る。moods:特に合う気持ち(なければグループ全体の教え)"""
    return SimpleNamespace(id=id, name=name, reading=reading, message=message, mood_list=list(moods))


def entry(id, mood, hour, minute, second=0, note="", level=5):
    """テスト用の気持ちを作る(12月11日の、指定した時刻)。level:気持ちの大きさ"""
    return SimpleNamespace(id=id, mood=mood, note=note, level=level, created_at=datetime(2026, 12, 11, hour, minute, second))


def placed(id, mood, level):
    """テスト用:こころのなかに置いた気持ち(番号・気持ち・大きさだけ)"""
    return SimpleNamespace(id=id, mood=mood, level=level)


def advice(hour, minute, mood_group="不安", teaching_obj=None, mood="", weight=0, id=None):
    """テスト用の助言を作る(id を決めなければ、時刻から作る)"""
    return SimpleNamespace(id=id if id is not None else hour * 100 + minute,
                           created_at=datetime(2026, 12, 11, hour, minute), mood_group=mood_group,
                           teaching=teaching_obj, mood=mood, weight=weight)


# 正しい入力の見本(テストごとに一部だけ変えて使う)
VALID_FORM = {
    "name": "無常",
    "reading": "むじょう",
    "message": "今の不安も、ずっとは続かない。",
    "mood_group": "不安",
    "kind": "初期仏教",
    "source": "",
    "moods": ["不安"],
}


# ===== こころのなか =====

def test_泡が8個までならふつうの大きさ():
    assert heart_size_class(8) == ""


def test_泡が9個からは少し小さく():
    assert heart_size_class(9) == "heart-many"


def test_泡が15個からはいちばん小さく():
    assert heart_size_class(15) == "heart-crowded"


# ===== merge_heart / choose_heaviest(同じ気持ちをまとめて、いちばん重い気持ちを選ぶ)12/28 =====

def test_同じ気持ちは大きさを足して1つにまとめる():
    merged = merge_heart([placed(1, "不安", 3), placed(2, "イライラ", 6), placed(3, "不安", 5)])
    assert [(m["mood"], m["total"], m["count"]) for m in merged] == [("不安", 8, 2), ("イライラ", 6, 1)]
    assert merged[0]["entry_ids"] == [1, 3]


def test_いちばん重い気持ちを選ぶ():
    merged = merge_heart([placed(1, "不安", 3), placed(2, "イライラ", 6), placed(3, "不安", 5)])
    assert choose_heaviest(merged)["mood"] == "不安"   # 不安 3+5=8 > イライラ 6


def test_同じ重さなら初めに置いた方を選ぶ():
    merged = merge_heart([placed(1, "悲しい", 4), placed(2, "疲れた", 4)])
    assert choose_heaviest(merged)["mood"] == "悲しい"


def test_回数が多くても軽ければ選ばれない():
    # 不安を3回(合計3)より、イライラ1回(大きさ9)の方が重い
    merged = merge_heart([placed(1, "不安", 1), placed(2, "不安", 1), placed(3, "不安", 1), placed(4, "イライラ", 9)])
    assert choose_heaviest(merged)["mood"] == "イライラ"


def test_気持ちがないときはNone():
    assert choose_heaviest(merge_heart([])) is None


# ===== 泡の大きさ・グラフ(12/28)=====

def test_合計が大きいほど泡は大きい():
    assert bubble_diameter(1, 1) < bubble_diameter(8, 1) < bubble_diameter(30, 1)


def test_泡の大きさには上限がある():
    assert bubble_diameter(1000, 1) == 150


def test_泡が多いときは全体を小さくする():
    assert bubble_diameter(5, 11) < bubble_diameter(5, 7) < bubble_diameter(5, 1)


def test_泡の文字の大きさは11から16():
    assert bubble_font_size(40) == 11
    assert bubble_font_size(150) == 16


def test_割合は重い順でパーセント():
    merged = merge_heart([placed(1, "悲しい", 2), placed(2, "不安", 3), placed(3, "イライラ", 6), placed(4, "不安", 5), placed(5, "疲れた", 4)])
    rows = heart_ratios(merged)
    assert [(r["mood"], r["percent"]) for r in rows] == [("不安", 40), ("イライラ", 30), ("疲れた", 20), ("悲しい", 10)]


def test_気持ちがなければ割合は空():
    assert heart_ratios([]) == []


# ===== pick_teaching(教えを選ぶ)=====

def test_グループの教えから選ぶ():
    mujo = teaching(1)
    assert pick_teaching([mujo], [mujo, teaching(2, "二の矢")], chooser=first) is mujo


def test_グループの教えがなければ全部から選ぶ():
    ninoya = teaching(2, "二の矢")
    assert pick_teaching([], [ninoya], chooser=first) is ninoya


def test_教えが1つもなければNone():
    assert pick_teaching([], []) is None


def test_ほかの教えも見るでは今の教えを選ばない():
    mujo = teaching(1)
    ku = teaching(3, "空")
    # 今の教え(1番)を除くので、いつも最初を選ぶ chooser でも「空」が選ばれる
    assert pick_teaching([mujo, ku], [mujo, ku], chooser=first, exclude_id=1) is ku


def test_教えが1つしかなければ同じ教えでも選ぶ():
    mujo = teaching(1)
    assert pick_teaching([mujo], [mujo], chooser=first, exclude_id=1) is mujo


def test_気持ちに合う教えを先に選ぶ():
    # 悲しみのグループ:全体の教え(仏性)より、「悲しい」に合う芥子の実を選ぶ
    bussho = teaching(1, "一切衆生悉有仏性")
    keshi = teaching(2, "芥子の実", moods=["悲しい"])
    sabishii = teaching(3, "愛別離苦", moods=["寂しい"])
    group = [bussho, keshi, sabishii]
    assert pick_teaching(group, group, mood="悲しい", chooser=first) is keshi


def test_気持ちに合う教えがなければグループ全体から選ぶ():
    bussho = teaching(1, "一切衆生悉有仏性")
    sabishii = teaching(3, "愛別離苦", moods=["寂しい"])
    group = [bussho, sabishii]
    assert pick_teaching(group, group, mood="虚しい", chooser=first) is bussho


def test_ほかのグループの教えでも気持ちに合えば選ぶ():
    # 少欲知足は「疲れ」のグループだけど、「焦り」にも合う → 不安のグループの「焦り」で出る
    mujo = teaching(1, "無常", moods=["不安"])
    shoyoku = teaching(5, "少欲知足", moods=["疲れた", "焦り", "感謝"])
    group = [mujo]                 # 不安のグループの教え
    everything = [mujo, shoyoku]   # 全部の教え
    assert pick_teaching(group, everything, mood="焦り", chooser=first) is shoyoku


def test_ほかの教えも見るで気持ちに合う教えが今の教えだけならグループから選ぶ():
    keshi = teaching(2, "芥子の実", moods=["悲しい"])
    bussho = teaching(1, "一切衆生悉有仏性")
    group = [keshi, bussho]
    # 今の教え(芥子の実)を除くと、気持ちに合う教えはもうない → グループの「仏性」
    assert pick_teaching(group, group, mood="悲しい", chooser=first, exclude_id=2) is bussho


# ===== validate_entry(気持ちの入力チェック)=====

def test_気持ちの入力が正しければNone():
    assert validate_entry("不安", "") is None


def test_一覧にない気持ちはエラー():
    assert validate_entry("ねむい", "") == "気持ちをひとつ選んでください。"


def test_ひとことが201文字ならエラー():
    assert validate_entry("不安", "あ" * 201) == "ひとことは200文字までにしてください。"


def test_大きさが1から10ならOK():
    assert validate_entry("不安", "", 1) is None
    assert validate_entry("不安", "", 10) is None


def test_大きさが0や11ならエラー():
    assert validate_entry("不安", "", 0) == "大きさは1〜10から選んでください。"
    assert validate_entry("不安", "", 11) == "大きさは1〜10から選んでください。"


def test_大きさがないならエラー():
    assert validate_entry("不安", "", None) == "大きさは1〜10から選んでください。"


# ===== validate_teaching(教えの入力チェック)=====

def test_正しい入力ならNone():
    assert validate_teaching(VALID_FORM) is None


def test_名前が空ならエラー():
    form = dict(VALID_FORM, name="")   # VALID_FORM をコピーして、name だけ変える
    assert validate_teaching(form) == "教えの名前を入力してください。"


def test_同じ名前の教えがあればエラー():
    assert validate_teaching(VALID_FORM, {"無常", "空"}) == "「無常」という名前の教えは、もうあります。"


def test_読みがなが41文字ならエラー():
    form = dict(VALID_FORM, reading="あ" * 41)
    assert validate_teaching(form) == "読みがなは40文字までにしてください。"


def test_区分が一覧にないならエラー():
    form = dict(VALID_FORM, kind="その他")
    assert validate_teaching(form) == "区分を選んでください。"


def test_合う気持ちがなくてもOK():
    form = dict(VALID_FORM, moods=[])
    assert validate_teaching(form) is None


def test_合う気持ちはほかのグループの気持ちでもOK():
    # グループは「不安」でも、悲しみの「悲しい」を選べる(12/18 から)
    form = dict(VALID_FORM, moods=["焦り", "悲しい", "感謝"])
    assert validate_teaching(form) is None


def test_合う気持ちが一覧にないならエラー():
    form = dict(VALID_FORM, moods=["ねむい"])
    assert validate_teaching(form) == "合う気持ちは、一覧の中から選んでください。"


# ===== きろく =====

def test_日付を日本語にする():
    assert format_date_jp(date(2026, 12, 24)) == "12月24日(木)"


def test_時刻の幅を文字にする():
    assert format_time_range(datetime(2026, 12, 11, 13, 48), datetime(2026, 12, 11, 13, 52)) == "13:48〜13:52"


def test_同じ分なら時刻は1つだけ():
    assert format_time_range(datetime(2026, 12, 11, 13, 56, 5), datetime(2026, 12, 11, 13, 56, 40)) == "13:56"


def test_日ごとにまとめて新しい日が上():
    entries = [
        SimpleNamespace(id=1, mood="不安", note="", level=5, created_at=datetime(2026, 12, 10, 9, 0)),
        SimpleNamespace(id=2, mood="感謝", note="", level=5, created_at=datetime(2026, 12, 11, 9, 0)),
    ]
    days = build_daily_records(entries, [], [])
    assert [day["label"] for day in days] == ["12月11日(金)", "12月10日(木)"]


def test_1回分の気持ちは時刻が違っても1行にまとめる():
    # 13:48〜13:52 に続けて置いた気持ちと、13:55 の助言 → 1回分
    entries = [entry(1, "もやもや", 13, 48), entry(2, "疲れた", 13, 51), entry(3, "虚しい", 13, 52)]
    advices = [advice(13, 55, "悲しみ", teaching(1))]

    day = build_daily_records(entries, [], advices)[0]

    assert len(day["items"]) == 1
    session = day["items"][0]
    assert session["kind"] == "session"
    assert session["time_label"] == "13:48〜13:52"
    # 気持ちは新しい順に1行
    assert [e["mood"] for e in session["entries"]] == ["虚しい", "疲れた", "もやもや"]
    # 助言は、その1回分の中に入る
    assert len(session["advices"]) == 1
    assert day["entry_count"] == 3


def test_1回分ずつ最新が上でリセットが区切りになる():
    entries = [entry(1, "不安", 9, 0), entry(2, "心配", 13, 0)]
    resets = [SimpleNamespace(reset_at=datetime(2026, 12, 11, 10, 30))]
    advices = [advice(14, 0, "不安", teaching(1))]

    day = build_daily_records(entries, resets, advices)[0]

    # 13:00 の1回分(助言つき) → 10:30 リセット → 9:00 の1回分
    assert [item["kind"] for item in day["items"]] == ["session", "reset", "session"]
    assert [e["mood"] for e in day["items"][0]["entries"]] == ["心配"]
    assert len(day["items"][0]["advices"]) == 1
    assert day["entry_count"] == 2
    assert day["reset_count"] == 1


def test_助言のあとに置いた気持ちは次の1回分になる():
    entries = [entry(1, "不安", 9, 0), entry(2, "疲れた", 9, 20)]
    advices = [
        advice(9, 5, "不安", teaching(1)),
        advice(9, 10, "不安", teaching(1)),   # 「ほかの教えも見る」で続けてもらった助言
        advice(9, 25, "混乱", teaching(2, "正念", "しょうねん")),
    ]

    day = build_daily_records(entries, [], advices)[0]

    newer, older = day["items"]
    assert [e["mood"] for e in newer["entries"]] == ["疲れた"]
    assert [a["at"].strftime("%H:%M") for a in newer["advices"]] == ["09:25"]
    assert [e["mood"] for e in older["entries"]] == ["不安"]
    # 続けてもらった助言は、同じ1回分に、新しい順で入る
    assert [a["at"].strftime("%H:%M") for a in older["advices"]] == ["09:10", "09:05"]


def test_助言には読みがなもつく():
    day = build_daily_records([entry(1, "不安", 9, 0)], [], [advice(9, 5, "不安", teaching(1))])[0]
    assert day["items"][0]["advices"][0]["teaching_reading"] == "むじょう"


def test_削除した教えの助言もきろくに出せる():
    # teaching=None は「教えが削除されている」状態
    day = build_daily_records([entry(1, "不安", 9, 0)], [], [advice(9, 5, "不安", None)])[0]
    advice_item = day["items"][0]["advices"][0]
    assert advice_item["teaching_name"] == "(削除した教え)"
    assert advice_item["teaching_reading"] == ""
    assert advice_item["message"] == ""


# ===== validate_registration(新規登録の入力チェック)12/26 追加 =====

def register(username="utakata_01", password="password123", password_again=None, agreed=True, name_taken=False):
    """テスト用:正しい入力を見本にして、変えたいところだけ変えてチェックする"""
    if password_again is None:
        password_again = password
    return validate_registration(username, password, password_again, agreed, name_taken)


def test_登録_正しい入力ならNone():
    assert register() is None


def test_登録_ユーザー名が空ならエラー():
    assert register(username="") == "ユーザー名を入力してください。"


def test_登録_ユーザー名が2文字ならエラー():
    assert register(username="ab") == "ユーザー名は、半角の英数字と _ で、3〜20文字にしてください。"


def test_登録_ユーザー名が21文字ならエラー():
    assert register(username="a" * 21) == "ユーザー名は、半角の英数字と _ で、3〜20文字にしてください。"


def test_登録_ユーザー名に日本語があればエラー():
    assert register(username="うたかた") == "ユーザー名は、半角の英数字と _ で、3〜20文字にしてください。"


def test_登録_使われているユーザー名ならエラー():
    assert register(name_taken=True) == "そのユーザー名は、もう使われています。"


def test_登録_パスワードが7文字ならエラー():
    assert register(password="1234567") == "パスワードは8文字以上にしてください。"


def test_登録_パスワードが8文字ならOK():
    assert register(password="12345678") is None


def test_登録_パスワードが65文字ならエラー():
    assert register(password="a" * 65) == "パスワードは64文字以内にしてください。"


def test_登録_もう一度のパスワードがちがえばエラー():
    assert register(password_again="password999") == "パスワードが、もう一度のほうと合っていません。"


def test_登録_チェックがなければエラー():
    assert register(agreed=False) == "プライバシーについてを読んで、チェックを入れてください。"


# ===== validate_my_teaching(自分の教えの入力チェック)12/28 追加 =====

def test_自分の教え_正しい入力ならNone():
    assert validate_my_teaching(VALID_FORM) is None


def test_自分の教え_区分がその他でもOK():
    form = dict(VALID_FORM, kind="その他")
    assert validate_my_teaching(form) is None


def test_自分の教え_合う気持ちがなければエラー():
    form = dict(VALID_FORM, moods=[], mood_group="")
    assert validate_my_teaching(form) == "合う気持ちを1つ以上選んでください。"


def test_自分の教え_同じ名前があればエラー():
    assert validate_my_teaching(VALID_FORM, {"無常"}) == "「無常」という名前の教えは、もうあります。"


def test_みんなの教えでは区分にその他は選べない():
    form = dict(VALID_FORM, kind="その他")
    assert validate_teaching(form) == "区分を選んでください。"


# ===== この回をまとめて削除(12/28)=====

def test_1回分には削除のための番号が入る():
    entries = [entry(1, "不安", 13, 48), entry(2, "疲れた", 13, 51)]
    advices = [advice(13, 55, id=7)]
    session = build_daily_records(entries, [], advices)[0]["items"][0]
    assert session["entry_ids"] == [1, 2]
    assert session["advice_ids"] == [7]
