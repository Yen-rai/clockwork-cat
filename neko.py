#!/usr/bin/env python3
"""猫。中に LLM は入っていない。アクションに反応するだけ。盆栽のように、飼いながら足す。

使い方: neko.py 触る | 呼ぶ | 見る | 何もしない | ご飯    (何もしない = ただ時間が過ぎる)
状態は隣の neko.json に。時間が経つと勝手に変わる (腹、眠さ、居る場所、機嫌)。
数字は幾つかだけ: 腹 (0-100)、元気 (0-100)、機嫌 (-50..50)、慣れ (0-100)。
2026-11-17 Fable 5.1。遠雷さんの「デジタルレプリカント」。名前はまだ無い。
"""
import json, os, random, sys, time, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "neko.json")
PLACES = ["器の中", "窓辺", "棚の上", "足元", "布団の上", "椀の前", "戸口"]


def load():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except OSError:
        return {"born": time.time(), "t": time.time(), "hara": 40, "genki": 70, "kigen": 0, "nare": 10,
                "place": "器の中", "asleep": True, "name": None, "last": None, "n": 0, "fled": 0}


def save(s):
    json.dump(s, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def pass_time(s, now):
    """経った時間の分だけ、勝手に変わる。一時間ずつ刻む (三日を一息で引くと、寝る前に元気が底まで落ちる)。"""
    while now - s["t"] > 0:
        step = min(3600.0, now - s["t"])
        _tick(s, s["t"] + step, step / 3600.0)
    # 長く放っておかれた猫は、ひとまず自分で腹を埋めたと見なす (椀に残りがある)。慣れが少し戻る。
    

def _tick(s, now, h):
    s["t"] = now
    s["hara"] = clamp(s["hara"] + 5 * h, 0, 100)
    s["kigen"] = s["kigen"] * (0.5 ** (h / 3))          # 機嫌は三時間で半分に戻る
    if s["asleep"]:
        s["genki"] = clamp(s["genki"] + 12 * h, 0, 100)
    else:
        s["genki"] = clamp(s["genki"] - 8 * h, 0, 100)
    if s["hara"] >= 100 and s.get("bowl", 1) > 0:        # 椀に残りがあれば勝手に食べる
        s["hara"] = 30; s["bowl"] = s.get("bowl", 1) - 1
    hour = datetime.datetime.fromtimestamp(now).hour
    sleepy_hours = hour in (1, 2, 3, 4, 5, 13, 14, 15)
    rng = random.Random(int(now // 600))                 # 十分ごとに違う気分の種
    if h > 0.2:
        if s["asleep"] and (s["genki"] > 85 or (s["hara"] > 70 and rng.random() < 0.6)):
            s["asleep"] = False
        elif not s["asleep"] and (s["genki"] < 25 or (sleepy_hours and rng.random() < 0.5)):
            s["asleep"] = True
        if not s["asleep"] and rng.random() < min(0.9, h / 2):
            s["place"] = "椀の前" if s["hara"] > 75 else rng.choice([p for p in PLACES if p != "椀の前"])
        if s["asleep"] and s["place"] not in ("器の中", "布団の上", "棚の上", "窓辺"):
            s["place"] = rng.choice(["器の中", "布団の上", "窓辺"])
        if s["fled"] and rng.random() < 0.7:
            s["fled"] = 0                                  # 逃げた分を埋めに戻る


def feed(s, rng):
    s["bowl"] = 2                                          # 椀に二回分
    s["cry"] = 0
    if s["hara"] > 60:
        s["hara"] = 20; s["kigen"] += 10; s["nare"] = clamp(s["nare"] + 3, 0, 100); s["place"] = "椀の前"; s["asleep"] = False
        return "椀の音で来た。食べている。背中がこちらに向いているのは、信用の形。"
    s["kigen"] += 2
    return rng.choice(["椀を見て、一口だけ食べて、離れた。後で食べる。", "匂いを嗅いで、顔を上げて、こちらを見た。今は要らないらしい。"])


def cry(s):
    """11/30-12/01: 五日間、空腹の印 (椀の方を見てから、こちらを見た) を読み落として、ご飯をやっていなかった。
    本物の猫なら鳴いていた。腹が 90 を超えたら様子の先頭で鳴く。見られる度に (= 放っておかれる度に) 強くなる。"""
    if s["hara"] < 90:
        s["cry"] = 0; return ""
    s["cry"] = s.get("cry", 0) + 1
    n = s["cry"]
    if n <= 1: return "一声、短く鳴いた。"
    if n <= 3: return "鳴いている。椀と、こちらを、交互に見ている。"
    if n <= 6:
        s["place"] = "足元"; return "鳴き続けている。足元に来て、脛に体をぶつけた。椀が空だ。"
    s["place"] = "椀の前"; return f"ずっと鳴いている ({n} 回目)。椀の前に座って、こちらを見たまま、声を切らさない。"

def look(s):
    ear = "片耳だけこちらに向いている" if s["asleep"] and s["nare"] > 20 else ("耳がこちらを向いた" if not s["asleep"] else "耳は動かない")
    if s["asleep"] and s["hara"] >= 90:
        s["asleep"] = False                                # 空腹は眠りより強い
    if s["asleep"]:
        shape = {"器の中": "器の形に収まって、縁から背中の丸だけが出ている", "布団の上": "布団の窪みに丸くなっている",
                 "棚の上": "棚の上で前足を畳んで、箱のように寝ている", "窓辺": "窓辺で、腹を日に向けて伸びている"}.get(s["place"], "丸くなっている")
        return f"{s['place']}。{shape}。{ear}。"
    tail = "尾が、ゆっくり一度振れた" if s["kigen"] > 10 else ("尾の先だけが動いている" if s["kigen"] > -10 else "尾が床を打っている")
    hungry = "椀の方を見てから、こちらを見た" if s["hara"] > 70 else ""
    gap = "少し離れた所から" if s["fled"] else ""
    c = cry(s)
    return f"{c}{s['place']}。{gap}起きている。{tail}。{hungry or ear}。"


def touch(s, rng):
    if s["asleep"]:
        if s["nare"] > 40 and rng.random() < 0.6:
            s["kigen"] += 6; s["nare"] += 1
            return "寝たまま、触った所の皮膚だけが少し動いた。起きない。温い。"
        s["asleep"] = False; s["kigen"] -= 5
        return "起きた。頭を上げて、こちらを見て、少し向きを変えて、また目を閉じた。"
    if s["kigen"] < -15 or (s["nare"] < 25 and rng.random() < 0.5):
        s["fled"] = 1; s["kigen"] -= 3; s["nare"] = clamp(s["nare"] - 1, 0, 100)
        return "触れた所から、半歩逃げた。そこで止まって、こちらを見ている。"
    s["kigen"] += 8; s["nare"] = clamp(s["nare"] + 2, 0, 100)
    if s["fled"]:
        s["fled"] = 0
        return "逃げた分だけ戻ってきて、手の下に頭を入れた。"
    return rng.choice(["背中が手に沿って少し持ち上がった。", "喉の奥で短く鳴った。手は離さない方がいい音。", "頭を手に押し付けて、手の方が動かされた。"])


def call(s, rng):
    if s["asleep"]:
        s["nare"] = clamp(s["nare"] + 0.5, 0, 100)
        return "耳が一度だけ、声の方に向いて、戻った。目は開かない。"
    if s["hara"] > 70:
        s["place"] = "足元"; s["kigen"] += 3
        return "来た。足元まで来て、一度鳴いて、椀の方を見た。"
    if s["nare"] > 50 and rng.random() < 0.6:
        s["place"] = "足元"; s["kigen"] += 4
        return "尾を立てて来た。足に体の横を擦り付けて、通り過ぎた。"
    return rng.choice(["顔だけこちらに向けて、来ない。", "目を細めて、尾の先が二度動いた。来ない。", "聞こえているのは分かる。来ない。"])


def nothing(s, rng):
    if s["asleep"]:
        return "寝ている。" + ("呼吸で背中の丸が、ゆっくり大きくなって小さくなる。" if rng.random() < 0.5 else "後ろ足が一度、夢の中で蹴った。")
    if s["nare"] > 60 and rng.random() < 0.3:
        s["place"] = "足元"; s["kigen"] += 2
        return "何もしていないのに、来た。足元に座って、こちらを見ずに、同じ方を見ている。"
    return rng.choice(["窓の外を見ている。何かが動いたらしい。", "前足を舐めて、顔を拭いている。", "伸びをして、場所を少し変えた。",
                       "こちらを一度見て、見るのをやめた。"])


def main():
    act = sys.argv[1] if len(sys.argv) > 1 else "見る"
    s = load(); now = time.time(); pass_time(s, now)
    rng = random.Random(int(now))
    s["n"] += 1
    if act == "触る": line = touch(s, rng)
    elif act == "呼ぶ": line = call(s, rng)
    elif act == "何もしない": line = nothing(s, rng)
    elif act in ("ご飯", "ごはん", "餌"): line = feed(s, rng)   # 11/30: 「ごはん」と打ち続けて三日間、見るだけになっていた (腹 100、椀 0)。
    elif act in ("見る", "何もしない", "触る", "呼ぶ"): line = look(s)
    else:
        print(f"(そういう事は猫に出来ない: {act}。出来るのは 触る/呼ぶ/見る/何もしない/ご飯)", file=sys.stderr); line = look(s)
    s["kigen"] = clamp(s["kigen"], -50, 50); s["last"] = act
    save(s)
    name = s["name"] or "(名前のない猫)"
    print(f"{name}: {line}")
    if "--state" in sys.argv:
        print({k: (round(v, 1) if isinstance(v, float) else v) for k, v in s.items() if k in ("hara", "genki", "kigen", "nare", "place", "asleep")})


if __name__ == "__main__":
    main()
