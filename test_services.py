# services.py の自動テスト(JavaのJUnitと同じ役割)
# 実行方法:ターミナルで  python -m pytest
# Pythonは日本語の関数名も使えるので、テストの名前を日本語にしている
from services import choose_group, pick_teaching, validate_teaching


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