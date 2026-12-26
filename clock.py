# 今の時刻を「日本時間」で返す部品(12/26 追加)
# サーバーの時計が日本時間とはかぎらない(世界標準時だと、日本より9時間おそい)。
# そのままだと「今日」の区切りが朝9時になってしまうので、アプリの中では、いつもこの関数で今の時刻を取る。
from datetime import datetime, timedelta, timezone

# 日本時間 = 世界標準時 + 9時間(日本には夏時間がないので、いつも +9 時間でよい)
JST = timezone(timedelta(hours=9), "JST")


def now_jst():
    """今の日本時間を返す。
    データベースには「どこの時間か」の印をつけずに保存しているので、印を外して(tzinfo=None)返す"""
    return datetime.now(JST).replace(tzinfo=None)
