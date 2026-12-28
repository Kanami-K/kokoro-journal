# 気持ちの一覧、グループ、教えの区分をまとめたファイル
# 変わらないものなので、データベースではなくコードに書いておく(設計書で決めたこと)

# 6つのグループに、気持ちが入っている(全部で21種類)
# key:CSSで色を分けるための英語の名前 / name:画面に出す名前 / moods:そのグループの気持ち
# 12/16 見直し:
#   - 「焦り」を混乱 → 不安 へ(「間に合わないかも」という不安に近い)
#   - 「もやもや」を怒り → 混乱 へ(怒りとは限らない、はっきりしない気持ち)
#   - 「疲れた」は混乱でも悲しみでもないので、新しく「疲れ」のグループを作り、「しんどい」も足した
MOOD_GROUPS = [
    {"key": "anxiety", "name": "不安", "moods": ["不安", "心配", "こわい", "そわそわ", "焦り"]},
    {"key": "anger", "name": "怒り", "moods": ["イライラ", "くやしい", "腹が立つ"]},
    {"key": "sad", "name": "悲しみ", "moods": ["落ち込み", "さみしい", "悲しい", "むなしい"]},
    {"key": "confused", "name": "混乱", "moods": ["ぐちゃぐちゃ", "迷い", "もやもや"]},
    {"key": "tired", "name": "疲れ", "moods": ["疲れた", "しんどい"]},
    {"key": "calm", "name": "おだやか", "moods": ["おだやか", "うれしい", "感謝", "わくわく"]},
]

# 教えの区分
KINDS = ["初期仏教", "大乗仏教", "密教"]
# 自分の教えで選べる区分(12/28)。ことわざや、家族のことばなども登録できるように「その他」を足す
MY_KINDS = KINDS + ["その他"]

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
