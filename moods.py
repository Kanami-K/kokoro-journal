# 気持ちの一覧、グループ、教えの区分をまとめたファイル
# 変わらないものなので、データベースではなくコードに書いておく(設計書で決めたこと)

# 5つのグループに、4つずつ気持ちが入っている
# key:CSSで色を分けるための英語の名前 / name:画面に出す名前 / moods:そのグループの気持ち
MOOD_GROUPS = [
    {"key": "anxiety", "name": "不安", "moods": ["不安", "心配", "こわい", "そわそわ"]},
    {"key": "anger", "name": "怒り", "moods": ["イライラ", "もやもや", "くやしい", "腹が立つ"]},
    {"key": "sad", "name": "悲しみ", "moods": ["落ち込み", "さみしい", "悲しい", "むなしい"]},
    {"key": "confused", "name": "混乱", "moods": ["ぐちゃぐちゃ", "迷い", "焦り", "疲れた"]},
    {"key": "calm", "name": "おだやか", "moods": ["おだやか", "うれしい", "感謝", "わくわく"]},
]

# 教えの区分
KINDS = ["初期仏教", "大乗仏教", "密教"]

# グループの名前から、色分け用の key を引くための辞書
# 例:GROUP_KEYS["不安"] → "anxiety"
GROUP_KEYS = {group["name"]: group["key"] for group in MOOD_GROUPS}


def find_group(mood):
    """気持ち(例:そわそわ)から、それが入っているグループを返す。なければ None"""
    for group in MOOD_GROUPS:
        if mood in group["moods"]:
            return group
    return None


def find_group_by_name(name):
    """グループの名前(例:不安)から、そのグループを返す。なければ None"""
    for group in MOOD_GROUPS:
        if group["name"] == name:
            return group
    return None