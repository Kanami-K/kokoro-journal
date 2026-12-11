# 気持ちの一覧と、そのグループをまとめたファイル
# 一覧は変わらないので、データベースではなくコードに書いておく(設計書で決めたこと)
# Javaでいうと、定数をまとめたクラスや enum のようなもの

# 5つのグループに、4つずつ気持ちが入っている
# key:CSSで色を分けるための英語の名前
# name:画面に出すグループ名
# moods:そのグループに入る気持ち
MOOD_GROUPS = [
    {"key": "anxiety", "name": "不安", "moods": ["不安", "心配", "こわい", "そわそわ"]},
    {"key": "anger", "name": "怒り", "moods": ["イライラ", "もやもや", "くやしい", "腹が立つ"]},
    {"key": "sad", "name": "悲しみ", "moods": ["落ち込み", "さみしい", "悲しい", "むなしい"]},
    {"key": "confused", "name": "混乱", "moods": ["ぐちゃぐちゃ", "迷い", "焦り", "疲れた"]},
    {"key": "calm", "name": "おだやか", "moods": ["おだやか", "うれしい", "感謝", "わくわく"]},
]


def find_group(mood):
    """気持ち(例:そわそわ)から、それが入っているグループを探して返す。
    一覧にない気持ちなら None(Javaの null)を返す。"""
    for group in MOOD_GROUPS:
        if mood in group["moods"]:
            return group
    return None