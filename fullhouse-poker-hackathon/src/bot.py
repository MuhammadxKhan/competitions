import random
import time
import logging
from itertools import combinations

_LOG = logging.getLogger(__name__)

try:
    import eval7
    _HAS_EVAL7 = True
except Exception:                                   # pragma: no cover
    eval7 = None
    _HAS_EVAL7 = False

BOT_NAME = "Khan\'t Fold Audited"
BOT_AVATAR = "robot_1"

SMALL_BLIND = 50
BIG_BLIND = 100

RANKS = "23456789TJQKA"
SUITS = "shdc"
_RANK_VAL = {r: i for i, r in enumerate(RANKS, start=2)}
_FULL_DECK = [r + s for r in RANKS for s in SUITS]
_CARD_CACHE = {c: eval7.Card(c) for c in _FULL_DECK} if _HAS_EVAL7 else {}
_RNG = random.Random(20260605)

# MC budget. Simulation count is capped by available wall-clock time.
_MC_DEADLINE = 0.44
_MC_MAXSIMS = 2200

# ---------------------------------------------------------------------------
# 169-hand heads-up preflop equity (Monte-Carlo generated offline).
# ---------------------------------------------------------------------------
PREFLOP_EQ = {
    "AA": 0.8543, "KK": 0.8277, "QQ": 0.7913, "JJ": 0.7743, "TT": 0.7531, "99": 0.7179,
    "88": 0.6956, "AKs": 0.6660, "AJs": 0.6632, "77": 0.6609, "AQs": 0.6567, "AKo": 0.6509,
    "ATs": 0.6441, "AQo": 0.6352, "ATo": 0.6309, "KJs": 0.6309, "KQs": 0.6299,
    "66": 0.6298, "A9s": 0.6288, "AJo": 0.6288, "A8s": 0.6174, "KQo": 0.6148,
    "A9o": 0.6147, "KTs": 0.6136, "KJo": 0.6105, "K9s": 0.6058, "55": 0.6056,
    "A8o": 0.6035, "A7s": 0.6034, "A5s": 0.6008, "QJs": 0.6005, "QTs": 0.5999,
    "KTo": 0.5991, "A7o": 0.5973, "A6s": 0.5960, "A4s": 0.5913, "QJo": 0.5837,
    "K7s": 0.5812, "A3s": 0.5806, "A6o": 0.5793, "K8s": 0.5785, "A5o": 0.5769,
    "K6s": 0.5765, "Q9s": 0.5755, "K9o": 0.5719, "QTo": 0.5705, "A2s": 0.5702,
    "JTs": 0.5692, "K8o": 0.5663, "A4o": 0.5654, "44": 0.5651, "K7o": 0.5620,
    "Q8s": 0.5604, "K5s": 0.5578, "A3o": 0.5574, "J9s": 0.5563, "Q9o": 0.5553,
    "JTo": 0.5537, "K4s": 0.5491, "T9s": 0.5464, "Q7s": 0.5439, "A2o": 0.5437,
    "K3s": 0.5389, "J9o": 0.5362, "Q6s": 0.5361, "K6o": 0.5351, "33": 0.5336,
    "J8s": 0.5336, "K5o": 0.5320, "Q8o": 0.5302, "J7s": 0.5293, "K2s": 0.5292,
    "K4o": 0.5267, "Q5s": 0.5262, "T8s": 0.5248, "K3o": 0.5242, "Q7o": 0.5183,
    "T9o": 0.5175, "Q4s": 0.5156, "J8o": 0.5101, "Q5o": 0.5089, "Q6o": 0.5086,
    "22": 0.5080, "Q2s": 0.5079, "Q3s": 0.5076, "98s": 0.5056, "K2o": 0.5053,
    "J5s": 0.5024, "J6s": 0.5016, "T7s": 0.5007, "J7o": 0.5006, "T8o": 0.4953,
    "T6s": 0.4948, "J3s": 0.4890, "Q4o": 0.4880, "J4s": 0.4857, "96s": 0.4829,
    "T7o": 0.4820, "T5s": 0.4811, "97s": 0.4793, "J5o": 0.4781, "Q3o": 0.4776,
    "98o": 0.4764, "87s": 0.4760, "J2s": 0.4745, "J6o": 0.4713, "Q2o": 0.4709,
    "86s": 0.4662, "97o": 0.4639, "J4o": 0.4633, "95s": 0.4598, "T4s": 0.4591,
    "T6o": 0.4578, "T2s": 0.4553, "J3o": 0.4547, "96o": 0.4490, "T3s": 0.4486,
    "76s": 0.4479, "87o": 0.4465, "J2o": 0.4460, "93s": 0.4384, "85s": 0.4382,
    "86o": 0.4381, "75s": 0.4378, "T5o": 0.4376, "94s": 0.4348, "84s": 0.4345,
    "65s": 0.4339, "95o": 0.4297, "T4o": 0.4296, "74s": 0.4288, "T3o": 0.4277,
    "92s": 0.4245, "54s": 0.4240, "85o": 0.4220, "T2o": 0.4214, "76o": 0.4194,
    "64s": 0.4171, "83s": 0.4101, "94o": 0.4075, "93o": 0.4030, "73s": 0.4025,
    "75o": 0.4018, "82s": 0.3996, "53s": 0.3992, "84o": 0.3990, "65o": 0.3983,
    "63s": 0.3945, "43s": 0.3934, "92o": 0.3918, "54o": 0.3866, "52s": 0.3857,
    "74o": 0.3805, "64o": 0.3792, "72s": 0.3788, "83o": 0.3768, "62s": 0.3699,
    "42s": 0.3677, "73o": 0.3668, "63o": 0.3654, "82o": 0.3619, "32s": 0.3559,
    "53o": 0.3538, "43o": 0.3518, "72o": 0.3481, "52o": 0.3394, "62o": 0.3375,
    "42o": 0.3336, "32o": 0.3207,
}

# canonical hands ordered strongest->weakest, with combo counts (6/4/12)
_RANK_ORDER = sorted(PREFLOP_EQ, key=lambda c: -PREFLOP_EQ[c])
def _combos_of(code):
    return 6 if len(code) == 2 else (4 if code.endswith("s") else 12)
_TOTAL_COMBOS = 1326

# position open thresholds keyed by players-to-act-behind (heads-up-eq units).
# Tuned aggressive: most bots over-fold, so stealing wide is +EV; the opponent
# model tightens this back up against stations/maniacs.
_OPEN_THRESH = {5: 0.586, 4: 0.565, 3: 0.538, 2: 0.508, 1: 0.493, 0: 0.480}


# Card / canonical-hand helpers

def _canon(cards):
    r1, s1 = cards[0][0], cards[0][1]
    r2, s2 = cards[1][0], cards[1][1]
    if _RANK_VAL[r1] < _RANK_VAL[r2]:
        r1, r2, s1, s2 = r2, r1, s2, s1
    if r1 == r2:
        return r1 + r2
    return r1 + r2 + ("s" if s1 == s2 else "o")


def _preflop_eq(cards):
    return PREFLOP_EQ.get(_canon(cards), 0.40)


def _range_codes(lo_frac, hi_frac):
    """Canonical codes whose cumulative combo-frequency midpoint falls in
    (lo,hi]. lo/hi are fractions of all 1326 combos. Strongest first."""
    lo = lo_frac * _TOTAL_COMBOS
    hi = hi_frac * _TOTAL_COMBOS
    out, acc = [], 0
    for code in _RANK_ORDER:
        c = _combos_of(code)
        mid = acc + c / 2.0
        if lo <= mid <= hi:
            out.append(code)
        acc += c
        if acc > hi:
            break
    return out or [_RANK_ORDER[0]]


def _expand(codes, blocked):
    """Concrete 2-card combos for canonical codes, excluding any blocked card."""
    combos = []
    for code in codes:
        r1, r2 = code[0], code[1]
        if len(code) == 2:                      # pair
            cs = [r1 + s for s in SUITS if (r1 + s) not in blocked]
            for i in range(len(cs)):
                for j in range(i + 1, len(cs)):
                    combos.append((cs[i], cs[j]))
        elif code.endswith("s"):                # suited
            for s in SUITS:
                a, b = r1 + s, r2 + s
                if a not in blocked and b not in blocked:
                    combos.append((a, b))
        else:                                   # offsuit
            for sa in SUITS:
                for sb in SUITS:
                    if sa == sb:
                        continue
                    a, b = r1 + sa, r2 + sb
                    if a not in blocked and b not in blocked:
                        combos.append((a, b))
    return combos


# Table geometry

def _players(state):
    ps = state.get("players") or []
    return ps if isinstance(ps, list) else []


def _bb_seat(state):
    bb = None
    for a in state.get("action_log", []) or []:
        if isinstance(a, dict) and a.get("action") == "big_blind":
            bb = _safe_int(a.get("seat"), 0)
    players = _players(state)
    n = max(1, len(players))
    if bb is None:
        bb = (_safe_int(state.get("seat_to_act"), 0) + n - 1) % n
    return bb


def _seat_info(state):
    players = _players(state)
    n = max(1, len(players))
    my_seat = _safe_int(state.get("seat_to_act"), 0)
    bb = _bb_seat(state)
    order = [(bb + 1 + k) % n for k in range(n)]
    try:
        mi = order.index(my_seat)
    except ValueError:
        mi = 0
    folded = {_safe_int(p.get("seat"), -99) for p in players if isinstance(p, dict) and (p.get("is_folded") or p.get("state") == "busted")}
    players_after = sum(1 for s in order[mi + 1:] if s not in folded)
    return n, my_seat, bb, players_after


def _live_opp_seats(state):
    me = _safe_int(state.get("seat_to_act"), 0)
    out = []
    for p in _players(state):
        if not isinstance(p, dict):
            continue
        seat = _safe_int(p.get("seat"), -99)
        if seat != me and not p.get("is_folded") and p.get("state") != "busted":
            out.append(seat)
    return out


def _seat_to_id(state):
    return {_safe_int(p.get("seat"), -99): p.get("bot_id") for p in _players(state) if isinstance(p, dict)}


# Opponent model (cross-hand). Keyed by stable bot_id.

class _OppStats:
    __slots__ = ("acts", "folds", "calls", "raises", "checks", "faced_aggr", "fold_to_aggr")
    def __init__(self):
        self.acts = self.folds = self.calls = self.raises = self.checks = 0
        self.faced_aggr = self.fold_to_aggr = 0
    @property
    def n(self):
        return self.acts
    def fold_rate(self):
        return (self.folds + 4.5) / (self.acts + 10.0)
    def aggr_freq(self):
        return (self.raises + 1.5) / (self.acts + 10.0)
    def fold_to_bet(self):
        return (self.fold_to_aggr + 4.0) / (self.faced_aggr + 8.0)
    def looseness(self):
        if self.acts < 8:
            return 1.0
        return max(0.55, min(1.9, (1.0 - self.fold_rate()) / 0.55))


def _build_opp_model(match_log, my_id):
    model, by_hand = {}, {}
    if not isinstance(match_log, list):
        return model
    for e in match_log[-220:]:
        if isinstance(e, dict):
            by_hand.setdefault(e.get("hand_num"), []).append(e)
    for hand_num in by_hand:
        pending = None
        for e in by_hand[hand_num]:
            bid, act = e.get("bot_id"), e.get("action")
            if bid is None:
                continue
            if act in ("small_blind", "big_blind", None, ""):
                continue
            if bid == my_id:
                if act in ("raise", "all_in"):
                    pending = bid
                continue
            st = model.get(bid) or model.setdefault(bid, _OppStats())
            st.acts += 1
            if pending is not None and pending != bid:
                st.faced_aggr += 1
                if act == "fold":
                    st.fold_to_aggr += 1
            if act == "fold":
                st.folds += 1
            elif act == "call":
                st.calls += 1
            elif act == "check":
                st.checks += 1
            elif act in ("raise", "all_in"):
                st.raises += 1
                pending = bid
    return model


def _current_aggressor_id(state):
    last = None
    for a in state.get("action_log", []) or []:
        if isinstance(a, dict) and a.get("action") in ("raise", "all_in"):
            last = _safe_int(a.get("seat"), -99)
    return _seat_to_id(state).get(last) if last is not None else None

# Range inference per opponent (this hand) -> (lo_frac, hi_frac)

def _infer_range(state, seat, model):
    n = max(1, len(_players(state)))
    bb = _bb_seat(state)
    pre_raise = calls = 0
    for a in state.get("action_log", []) or []:
        if not isinstance(a, dict) or a.get("action") in ("small_blind", "big_blind") or _safe_int(a.get("seat"), -999) != seat:
            continue
        act = a.get("action")
        if act in ("raise", "all_in"):
            pre_raise += 1
        elif act == "call":
            calls += 1
    order = [(bb + 1 + k) % n for k in range(n)]
    try:
        pos_idx = order.index(seat)
    except ValueError:
        pos_idx = n // 2
    late = pos_idx >= n - 3

    if pre_raise >= 2:
        lo, hi = 0.0, 0.07
    elif pre_raise == 1:
        lo, hi = 0.0, (0.26 if late else 0.17)
    elif calls >= 1:
        lo, hi = 0.04, 0.42
    else:
        lo, hi = 0.0, 0.55

    st = model.get(_seat_to_id(state).get(seat))
    if st is not None and st.n >= 8:
        f = st.looseness()
        hi = min(0.95, hi * f)
        if f > 1.2:
            lo *= 0.5
        # A calling station's true range is ~everything; a maniac's is very wide.
        # Model that explicitly so our equity (and thus value betting) is right.
        if st.fold_to_bet() < 0.30 and st.aggr_freq() < 0.15:
            lo, hi = 0.0, 0.95
        elif st.aggr_freq() > 0.30:
            lo, hi = 0.0, max(hi, 0.85)
    if pre_raise >= 3:
        hi = min(hi, 0.04)
    return max(0.0, lo), max(lo + 0.02, hi)



# ---------------------------------------------------------------------------
# Fallback made-hand / board helpers.  eval7 gives the equity; these give cheap
# tactical guardrails so we do not call off stacks with naked one-pair hands.
# ---------------------------------------------------------------------------

def _safe_int(x, default=0):
    try:
        return int(x)
    except Exception:
        return default


def _can_check(state):
    return bool(state.get("can_check")) or _safe_int(state.get("amount_owed")) <= 0


def _hand_value_5(cards):
    vals, suits = [], []
    for c in cards:
        if isinstance(c, str) and len(c) >= 2 and c[0] in _RANK_VAL:
            vals.append(_RANK_VAL[c[0]])
            suits.append(c[1])
    if len(vals) != 5:
        return (0, (0,))
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    unique = sorted(set(vals), reverse=True)
    low_unique = unique[:]
    if 14 in low_unique:
        low_unique.append(1)
    straight_high = 0
    for i in range(len(low_unique) - 4):
        w = low_unique[i:i + 5]
        if len(set(w)) == 5 and w[0] - w[4] == 4:
            straight_high = max(straight_high, 5 if w[0] == 1 else w[0])
    flush = len(set(suits)) == 1
    if flush and straight_high:
        return (8, (straight_high,))
    if ordered[0][1] == 4:
        quad = ordered[0][0]
        kicker = max(v for v in vals if v != quad)
        return (7, (quad, kicker))
    if ordered[0][1] == 3 and len(ordered) > 1 and ordered[1][1] == 2:
        return (6, (ordered[0][0], ordered[1][0]))
    if flush:
        return (5, tuple(sorted(vals, reverse=True)))
    if straight_high:
        return (4, (straight_high,))
    if ordered[0][1] == 3:
        trips = ordered[0][0]
        ks = sorted([v for v in vals if v != trips], reverse=True)
        return (3, (trips,) + tuple(ks))
    if len(ordered) > 1 and ordered[0][1] == 2 and ordered[1][1] == 2:
        pairs = sorted([v for v, c in counts.items() if c == 2], reverse=True)
        kicker = max(v for v in vals if counts[v] == 1)
        return (2, tuple(pairs) + (kicker,))
    if ordered[0][1] == 2:
        pair = ordered[0][0]
        ks = sorted([v for v in vals if v != pair], reverse=True)
        return (1, (pair,) + tuple(ks))
    return (0, tuple(sorted(vals, reverse=True)))


def _made_category(hero, board):
    cards = list(hero or []) + list(board or [])
    if len(cards) < 5:
        return 0
    best = None
    for combo in combinations(cards, 5):
        v = _hand_value_5(combo)
        if best is None or v > best:
            best = v
    return best[0] if best else 0


def _pair_tier(hero, board):
    if not hero or not board:
        return ""
    cat = _made_category(hero, board)
    if cat >= 2:
        return "two_pair_plus"
    if cat != 1:
        return ""
    hv = [_RANK_VAL.get(c[0], 2) for c in hero if isinstance(c, str) and c]
    bv = sorted([_RANK_VAL.get(c[0], 2) for c in board if isinstance(c, str) and c], reverse=True)
    if len(hv) < 2 or not bv:
        return "weak_pair"
    if hv[0] == hv[1] and hv[0] > bv[0]:
        return "overpair"
    if bv[0] in hv:
        return "top_pair"
    ub = sorted(set(bv), reverse=True)
    if len(ub) > 1 and ub[1] in hv:
        return "second_pair"
    return "weak_pair"


def _draw_profile(hero, board):
    if len(board or []) >= 5:
        return {"flush_draw": False, "open_ender": False, "gutshot": False, "two_over": False}
    cards = list(hero or []) + list(board or [])
    vals = [_RANK_VAL.get(c[0], 2) for c in cards if isinstance(c, str) and c]
    suits = [c[1] for c in cards if isinstance(c, str) and len(c) > 1]
    hero_suits = [c[1] for c in hero if isinstance(c, str) and len(c) > 1]
    hero_vals = [_RANK_VAL.get(c[0], 2) for c in hero if isinstance(c, str) and c]
    board_vals = [_RANK_VAL.get(c[0], 2) for c in board if isinstance(c, str) and c]
    suit_counts = {}
    for s in suits:
        suit_counts[s] = suit_counts.get(s, 0) + 1
    flush_draw = max(suit_counts.values(), default=0) < 5 and any(
        cnt == 4 and s in hero_suits for s, cnt in suit_counts.items())
    ranks = set(vals)
    if 14 in ranks:
        ranks.add(1)
    missing_ranks = set()
    straight = False
    for start in range(1, 11):
        w = set(range(start, start + 5))
        have = len(w & ranks)
        if have == 5:
            straight = True
            break
        if have == 4:
            missing = next(iter(w - ranks))
            missing_ranks.add(14 if missing == 1 else missing)
    open_ender = not straight and len(missing_ranks) >= 2
    gutshot = not straight and len(missing_ranks) == 1
    two_over = bool(board_vals and len(hero_vals) == 2
                    and hero_vals[0] != hero_vals[1] and min(hero_vals) > max(board_vals))
    return {"flush_draw": flush_draw, "open_ender": open_ender, "gutshot": gutshot, "two_over": two_over}
    
    
def _board_texture(board):
    vals = [_RANK_VAL.get(c[0], 2) for c in board if isinstance(c, str) and c]
    suits = [c[1] for c in board if isinstance(c, str) and len(c) > 1]
    if len(vals) < 3:
        return 0.0
    suit_counts = {}
    for s in suits:
        suit_counts[s] = suit_counts.get(s, 0) + 1
    unique = sorted(set(vals))
    connected = 0
    for i in range(len(unique)):
        for j in range(i + 1, len(unique)):
            if abs(unique[i] - unique[j]) <= 4:
                connected += 1
    score = 0.0
    if suit_counts and max(suit_counts.values()) >= 3:
        score += 0.23
    elif suit_counts and max(suit_counts.values()) == 2:
        score += 0.07
    if connected >= 3:
        score += 0.18
    if len(unique) < len(vals):
        score += 0.08
    return max(0.0, min(0.55, score))


def _fallback_equity(hero, board, n_opp):
    # Only used if eval7 is unavailable; intentionally conservative.
    if len(hero) != 2:
        return 0.0
    if not board:
        return max(0.05, min(0.90, _preflop_eq(hero) - 0.055 * max(0, n_opp - 1)))
    made = _made_category(hero, board)
    draw = _draw_profile(hero, board)
    base = [0.18, 0.36, 0.56, 0.68, 0.78, 0.84, 0.90, 0.95, 0.98][min(8, made)]
    if draw["flush_draw"]:
        base += 0.09
    if draw["open_ender"]:
        base += 0.07
    elif draw["gutshot"]:
        base += 0.03
    if draw["two_over"] and len(board) <= 4:
        base += 0.02
    base -= 0.055 * max(0, n_opp - 1)
    return max(0.03, min(0.97, base))


# ---------------------------------------------------------------------------
# Range-aware Monte-Carlo equity
# ---------------------------------------------------------------------------

def _showdown_share(hv, opp_vals):
    if not opp_vals:
        return 1.0
    if hv < max(opp_vals):
        return 0.0
    return 1.0 / (1 + sum(v == hv for v in opp_vals))


def _sample_joint_ranges(ranges, rng):
    used = set()
    holdings = []
    for r in ranges:
        a, b = rng.choice(r)
        if a == b or a in used or b in used:
            return None
        used.update((a, b))
        holdings.append((a, b))
    return holdings


def _equity_vs_ranges(hero, board, opp_ranges, deadline, max_sims=_MC_MAXSIMS):
    if not opp_ranges:
        return 1.0
    if not _HAS_EVAL7:
        return _fallback_equity(hero, board, len(opp_ranges))

    known = list(hero) + list(board)
    if len(hero) != 2 or len(board) not in (0, 3, 4, 5):
        raise ValueError("Invalid hero or board length")
    if len(known) != len(set(known)) or any(c not in _CARD_CACHE for c in known):
        raise ValueError("Invalid or duplicate cards")

    base_block = set(known)
    hero_c = [_CARD_CACHE[c] for c in hero]
    board_c = [_CARD_CACHE[c] for c in board]
    need_board = 5 - len(board)
    n_opp = len(opp_ranges)

    if n_opp >= 5:
        max_sims = min(max_sims, 650)
    elif n_opp >= 3:
        max_sims = min(max_sims, 1050)
    elif len(board) == 5:
        max_sims = min(max_sims, 1500)

    ranges = []
    for r in opp_ranges:
        legal = sorted({tuple(sorted(h)) for h in r if len(h) == 2 and h[0] != h[1]
                        and all(c in _CARD_CACHE for c in h) and not base_block.intersection(h)})
        if not legal:
            raise ValueError("Empty opponent range")
        ranges.append(legal)

    base_avail = [c for c in _FULL_DECK if c not in base_block]
    total = 0.0
    sims = attempts = 0

    while sims < max_sims and attempts < max_sims * 100 and time.perf_counter() < deadline:
        attempts += 1
        holdings = _sample_joint_ranges(ranges, _RNG)
        if holdings is None:
            continue
        used = {c for h in holdings for c in h}
        avail = [c for c in base_avail if c not in used]
        if len(avail) < need_board:
            raise ValueError("Insufficient remaining cards")
        extra = _RNG.sample(avail, need_board) if need_board else []
        full_board = board_c + [_CARD_CACHE[c] for c in extra]
        hv = eval7.evaluate(hero_c + full_board)
        opp_vals = [eval7.evaluate([_CARD_CACHE[a], _CARD_CACHE[b]] + full_board)
                    for a, b in holdings]
        total += _showdown_share(hv, opp_vals)
        sims += 1

    if not sims:
        raise RuntimeError("No compatible range samples")
    return total / sims
    
def _build_opp_ranges(state, model):
    ranges = []
    blocked = set(state.get("your_cards") or []) | set(state.get("community_cards") or [])
    for seat in _live_opp_seats(state):
        lo, hi = _infer_range(state, seat, model)
        ranges.append(_expand(_range_codes(lo, hi), blocked))
    return ranges


# ---------------------------------------------------------------------------
# Action helpers
# ---------------------------------------------------------------------------

def _fold_or_check(state):
    return {"action": "check"} if _can_check(state) else {"action": "fold"}


def _legal_raise(state, target, max_stack_fraction=0.55, abs_cap=12000, allow_allin=False):
    my_bet = max(0, _safe_int(state.get("your_bet_this_street")))
    stack = max(0, _safe_int(state.get("your_stack")))
    current_bet = max(0, _safe_int(state.get("current_bet")))
    min_raise_to = max(0, _safe_int(state.get("min_raise_to")))
    cap = my_bet + stack
    if cap <= current_bet or cap < min_raise_to:
        return {"action": "check"} if _can_check(state) else {"action": "call"}
    target = max(min_raise_to, current_bet, int(round(target)))

    if not allow_allin and stack > 1400:
        target = min(target, my_bet + int(stack * max_stack_fraction))
        if abs_cap is not None and min_raise_to <= abs_cap:
            target = min(target, abs_cap)
        target = max(target, min_raise_to)

    if allow_allin and target >= int(0.92 * cap):
        return {"action": "all_in"}
    if target >= cap:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(target)}


def _raise_sized(state, fraction, min_abs=0, max_stack_fraction=0.55, abs_cap=12000, allow_allin=False):
    pot = max(1, _safe_int(state.get("pot")))
    current_bet = max(0, _safe_int(state.get("current_bet")))
    target = current_bet + max(int(min_abs), int(round(pot * fraction)))
    return _legal_raise(state, target, max_stack_fraction, abs_cap, allow_allin)


def _was_aggressor(state, my_seat):
    last = None
    for a in state.get("action_log", []) or []:
        if isinstance(a, dict) and a.get("action") in ("raise", "all_in"):
            last = _safe_int(a.get("seat"), -99)
    return last == my_seat


def _opponents_behind_ids(state, bb_seat):
    n = len(state.get("players") or [])
    if n <= 0:
        return []
    my_seat = state.get("seat_to_act", 0)
    order = [(bb_seat + 1 + k) % n for k in range(n)]
    folded = {p.get("seat") for p in state.get("players", []) if p.get("is_folded") or p.get("state") == "busted"}
    s2i = _seat_to_id(state)
    try:
        mi = order.index(my_seat)
    except ValueError:
        mi = 0
    return [s2i.get(s) for s in order[mi + 1:] if s not in folded]


# ---------------------------------------------------------------------------
# Decision logic
# ---------------------------------------------------------------------------

def _hand_traits(cards):
    code = _canon(cards)
    high = _RANK_VAL.get(code[0], 2)
    low = _RANK_VAL.get(code[1], 2)
    pair = len(code) == 2
    suited = len(code) == 3 and code.endswith("s")
    gap = 0 if pair else max(0, high - low - 1)
    return high, low, pair, suited, gap, code


def _effective_stack(state):
    my = state.get("seat_to_act", 0)
    eff = max(1, _safe_int(state.get("your_stack")) + _safe_int(state.get("your_bet_this_street")))
    for p in state.get("players", []) or []:
        if p.get("seat") == my or p.get("is_folded") or p.get("state") == "busted":
            continue
        opp = _safe_int(p.get("stack")) + _safe_int(p.get("bet_this_street"))
        if opp > 0:
            eff = min(eff, opp)
    return max(1, eff)


def _decide_preflop(state, model, deadline):
    hero = list(state.get("your_cards") or [])
    if len(hero) != 2:
        return _fold_or_check(state)
    n, my_seat, bb, players_after = _seat_info(state)
    eq_hu = _preflop_eq(hero)
    high, low, pair, suited, gap, code = _hand_traits(hero)
    owed = max(0, _safe_int(state.get("amount_owed")))
    pot = max(1, _safe_int(state.get("pot")))
    stack = max(0, _safe_int(state.get("your_stack")))
    my_bet = max(0, _safe_int(state.get("your_bet_this_street")))
    cur = max(0, _safe_int(state.get("current_bet")))
    can_check = _can_check(state)
    eff_bb = _effective_stack(state) / float(BIG_BLIND)
    raises = sum(1 for a in state.get("action_log", []) or [] if isinstance(a, dict) and a.get("action") in ("raise", "all_in"))
    callers = sum(1 for a in state.get("action_log", []) or [] if isinstance(a, dict) and a.get("action") == "call")
    facing = (cur > BIG_BLIND or raises > 0) and not can_check
    in_blind = my_seat == bb or my_seat == ((bb - 1) % max(2, n))

    # Short stacks: do not bleed, but calling off is tighter than open-jamming.
    if eff_bb <= 9.5:
        push = 0.605 if facing else (0.548 if players_after <= 1 else 0.568)
        if eq_hu >= push or (pair and high >= 7) or (high == 14 and low >= 9 and suited):
            return {"action": "all_in"}
        if can_check:
            return {"action": "check"}
        if owed <= max(120, 0.16 * pot) and eq_hu >= 0.50:
            return {"action": "call"}
        return {"action": "fold"}

    # Unopened / limped: finals target is "Jew" bot level aggression, not Q2 passive call.
    if not facing:
        thresh = _OPEN_THRESH.get(min(players_after, 5), 0.54)
        behind = [model[i] for i in _opponents_behind_ids(state, bb) if i in model and model[i].n >= 6]
        if behind:
            avg_ftb = sum(s.fold_to_bet() for s in behind) / len(behind)
            avg_aggr = sum(s.aggr_freq() for s in behind) / len(behind)
            thresh -= min(max(0.0, avg_ftb - 0.46) * 0.13, 0.055)
            if avg_aggr > 0.28:
                thresh += min((avg_aggr - 0.28) * 0.10, 0.025)
        if players_after <= 1 and (suited or gap <= 1) and high >= 8:
            thresh -= 0.012
        if callers and players_after <= 2:
            thresh -= 0.012

        if eq_hu >= thresh:
            base_bb = 2.85 if players_after >= 4 else (2.60 if players_after >= 2 else 2.32)
            if callers:
                base_bb += min(1.15, 0.48 * callers)
            target = max(state.get("min_raise_to", 0), int(round(base_bb * BIG_BLIND)))
            return _legal_raise(state, target, max_stack_fraction=0.36, abs_cap=850)

        # Big-blind option over limps: raise playable hands sometimes, otherwise check.
        if can_check:
            playable = pair or suited or gap <= 1 or eq_hu >= 0.505 or (high >= 12 and low >= 7)
            station_behind = any(model.get(i) and model[i].fold_to_bet() < 0.30 for i in _opponents_behind_ids(state, bb))
            if callers and playable and not station_behind:
                p = 0.30 + (0.12 if eq_hu >= 0.55 else 0.0)
                if _RNG.random() < p:
                    return _raise_sized(state, 0.0, min_abs=230, max_stack_fraction=0.30, abs_cap=850)
            return {"action": "check"}

        # Fewer passive completions: only cheap calls with equity-realising hands.
        if owed <= max(100, pot * 0.12) and (pair or suited or gap <= 1 or eq_hu >= 0.515):
            return {"action": "call"}
        if players_after <= 1 and eq_hu >= thresh - 0.020 and _RNG.random() < 0.16:
            return _raise_sized(state, 0.0, min_abs=240, max_stack_fraction=0.28, abs_cap=800)
        return {"action": "fold"}

    # Facing a raise: choose 3-bet/fold more often, call less often.
    raiser_id = _current_aggressor_id(state)
    raiser = model.get(raiser_id)
    rseat = next((s for s, i in _seat_to_id(state).items() if i == raiser_id), None)
    lo, hi = _infer_range(state, rseat, model) if rseat is not None else (0.0, 0.16)
    combos = _expand(_range_codes(lo, hi), set(hero))
    eq = _equity_vs_ranges(hero, [], [combos], min(deadline, time.perf_counter() + 0.15), max_sims=650) if combos else eq_hu

    pot_odds = owed / float(max(1, pot + owed))
    risk = owed / float(max(1, _effective_stack(state)))
    raise_bb = cur / float(BIG_BLIND)
    threebet_plus = raises >= 2 or cur >= 5 * BIG_BLIND
    premium_pair = pair and high >= 12
    good_pair = pair and high >= 10
    premium_unpaired = code in ("AKs", "AKo", "AQs") or (high == 14 and low >= 12 and suited)

    if premium_pair:
        return _raise_sized(state, 0.0, min_abs=max(int(cur * 1.75), 320), max_stack_fraction=0.72, abs_cap=6500, allow_allin=(high >= 13 and risk > 0.30))
    if good_pair and not threebet_plus and risk < 0.28:
        if _RNG.random() < 0.70:
            return _raise_sized(state, 0.0, min_abs=max(int(cur * 1.55), 280), max_stack_fraction=0.55, abs_cap=4800)
        return {"action": "call"}
    if premium_unpaired and not threebet_plus and risk < 0.22:
        return _raise_sized(state, 0.0, min_abs=max(int(cur * 1.50), 260), max_stack_fraction=0.46, abs_cap=4200)

    foldy = raiser is not None and raiser.n >= 6 and raiser.fold_to_bet() > 0.57
    station = raiser is not None and raiser.n >= 8 and raiser.fold_to_bet() < 0.30
    if (not threebet_plus and foldy and not station and players_after <= 1 and risk < 0.13
            and 0.52 <= eq < 0.66 and (suited or high == 14 or pair)):
        if _RNG.random() < 0.35:
            return _raise_sized(state, 0.0, min_abs=max(int(cur * 1.45), 240), max_stack_fraction=0.34, abs_cap=3200)

    # Call only where pot odds and realisation justify it.
    margin = 0.058 + 0.030 * max(0, players_after - 1)
    if in_blind and raise_bb <= 2.6:
        margin -= 0.030
    elif in_blind and raise_bb <= 3.2:
        margin -= 0.015
    if threebet_plus:
        margin += 0.050
    if code in ("AJo", "ATo", "KQo", "KJo", "QJo", "QTo") and raise_bb >= 3.0:
        margin += 0.050
    if risk > 0.24:
        margin += min(0.11, risk * 0.20)
    margin = max(0.015, min(0.17, margin))

    if pair and risk < 0.075 and raise_bb <= 4.0 and eq >= pot_odds + margin - 0.025:
        return {"action": "call"}
    if suited and gap <= 2 and high >= 8 and raise_bb <= 3.0 and risk < 0.085 and eq >= pot_odds + margin - 0.020:
        return {"action": "call"}
    if eq >= pot_odds + margin and risk < 0.28:
        return {"action": "call"}
    return _fold_or_check(state)


def _decide_postflop(state, deadline, model):
    my_seat = state.get("seat_to_act", 0)
    opp_seats = _live_opp_seats(state)
    n_opp = max(1, len(opp_seats))
    pot = max(1, _safe_int(state.get("pot")))
    owed = max(0, _safe_int(state.get("amount_owed")))
    stack = max(0, _safe_int(state.get("your_stack")))
    my_bet = max(0, _safe_int(state.get("your_bet_this_street")))
    board = list(state.get("community_cards") or [])
    hero = list(state.get("your_cards") or [])
    street = str(state.get("street", "flop"))
    river = street == "river" or len(board) >= 5
    can_check = _can_check(state)

    eq = _equity_vs_ranges(hero, board, _build_opp_ranges(state, model), deadline)
    made = _made_category(hero, board)
    tier = _pair_tier(hero, board)
    draws = _draw_profile(hero, board)
    texture = _board_texture(board)
    strong_draw = draws["flush_draw"] or draws["open_ender"]
    weak_draw = strong_draw or draws["gutshot"] or draws["two_over"]
    was_agg = _was_aggressor(state, my_seat)

    lone = model.get(_seat_to_id(state).get(opp_seats[0])) if n_opp == 1 and opp_seats else None
    lone_foldy = lone is not None and lone.n >= 6 and lone.fold_to_bet() > 0.56
    lone_station = lone is not None and lone.n >= 8 and lone.fold_to_bet() < 0.30
    lone_maniac = lone is not None and lone.n >= 8 and lone.aggr_freq() > 0.31

    if can_check:
        value_line = 0.565 + 0.045 * (n_opp - 1)
        if tier in ("overpair", "top_pair"):
            value_line -= 0.020
        if lone_station:
            value_line -= 0.055
        if texture > 0.25 and made <= 1:
            value_line += 0.020

        if made >= 5 or eq >= 0.86:
            return _raise_sized(state, 0.78 if not river else 0.88, min_abs=210, max_stack_fraction=0.78, abs_cap=None if made >= 6 else 12000, allow_allin=(made >= 6))
        if made >= 3 or eq >= value_line:
            frac = 0.56
            if texture > 0.18 or lone_station or n_opp >= 3:
                frac = 0.66
            if river and tier in ("top_pair", "overpair") and not lone_station:
                frac = 0.42
            return _raise_sized(state, frac, min_abs=160 if not river else 180, max_stack_fraction=0.48 if not river else 0.55, abs_cap=6500)

        # Heads-up initiative is where finals chips are won: small c-bets, not
        # passive checks.  Do not bluff calling stations.
        if not river and n_opp == 1 and not lone_station:
            p = 0.0
            if was_agg and eq >= 0.23:
                p = 0.56
            elif eq >= 0.30:
                p = 0.24
            if strong_draw:
                p += 0.15
            elif weak_draw:
                p += 0.05
            if lone_foldy:
                p += 0.20
            if texture <= 0.18:
                p += 0.06
            if _RNG.random() < min(0.88, p):
                return _raise_sized(state, 0.44 if not strong_draw else 0.52, min_abs=140, max_stack_fraction=0.32, abs_cap=2600)

        if not river and n_opp == 2 and was_agg and (eq >= 0.35 or strong_draw) and _RNG.random() < 0.32:
            return _raise_sized(state, 0.46, min_abs=145, max_stack_fraction=0.30, abs_cap=2400)

        if river and n_opp == 1 and lone_foldy and made == 0 and _RNG.random() < 0.10:
            return _raise_sized(state, 0.48, min_abs=160, max_stack_fraction=0.25, abs_cap=2200)
        return {"action": "check"}

    # Facing a bet: this is the call-rate/bust-rate fix.
    pot_odds = owed / float(max(1, pot + owed))
    bet_frac = owed / float(max(1, pot))
    risk = owed / float(max(1, _effective_stack(state)))
    bettor = model.get(_current_aggressor_id(state))

    margin = 0.040 + 0.032 * max(0, n_opp - 1) + min(0.115, risk * 0.24)
    if texture > 0.22 and made <= 1:
        margin += 0.025
    if river:
        margin += 0.035
    if bettor is not None and bettor.n >= 6:
        if bettor.aggr_freq() > 0.31:
            margin -= 0.050
        elif bettor.fold_to_bet() > 0.55 and bettor.aggr_freq() < 0.14:
            margin += 0.045

    # Raise clear value instead of passively calling.
    if (made >= 5 or eq >= 0.84) and stack > owed:
        return _raise_sized(state, 0.82 if not river else 0.92, min_abs=max(2 * owed, 230), max_stack_fraction=0.80 if not river else 0.90, abs_cap=None if made >= 6 else 12000, allow_allin=(made >= 6))
    if (made >= 4 or made == 3 or tier == "two_pair_plus" or (tier in ("overpair", "top_pair") and eq >= 0.74 and not river)) and stack > owed:
        if n_opp == 1 and not lone_station and bet_frac <= 0.70 and _RNG.random() < 0.42:
            return _raise_sized(state, 0.66, min_abs=max(2 * owed, 190), max_stack_fraction=0.55, abs_cap=6000)
        return {"action": "call"}

    # No medium-hand hero calls for stack. This is where Q2 was weakest.
    if risk > 0.32 and made <= 2 and eq < max(0.68, pot_odds + margin + 0.055):
        return {"action": "fold"}
    if river and tier in ("weak_pair", "second_pair", "top_pair") and bet_frac >= 0.48 and not lone_maniac:
        if eq < pot_odds + max(0.09, margin):
            return {"action": "fold"}

    if tier == "overpair" and eq >= pot_odds + max(0.0, margin - 0.035):
        return {"action": "call"}
    if tier == "top_pair" and bet_frac <= (0.75 if not river else 0.48) and eq >= pot_odds + margin + (0.015 if river else 0.0):
        return {"action": "call"}
    if tier == "second_pair" and not river and bet_frac <= 0.32 and eq >= pot_odds + margin - 0.005:
        return {"action": "call"}
    if made >= 2 and eq >= pot_odds + margin:
        return {"action": "call"}
    if strong_draw and not river and eq >= pot_odds + margin - 0.035:
        return {"action": "call"}
    if weak_draw and n_opp == 1 and not river and bet_frac <= 0.24 and eq >= pot_odds:
        return {"action": "call"}
    if lone_maniac and n_opp == 1 and not river and weak_draw and bet_frac <= 0.34 and eq >= pot_odds:
        return {"action": "call"}
    return {"action": "fold"}


def decide(game_state: dict) -> dict:
    try:
        if not isinstance(game_state, dict):
            return {"action": "fold"}
        if game_state.get("type") == "warmup":
            return {"action": "check"}
        deadline = time.perf_counter() + (_MC_DEADLINE if _HAS_EVAL7 else 0.18)
        players = game_state.get("players") or []
        seat = game_state.get("seat_to_act", 0)
        my_id = None
        # Prefer explicit seat matching. Some engines keep players ordered by seat,
        # but this remains correct even if the list order changes.
        for p in players if isinstance(players, list) else []:
            if isinstance(p, dict) and _safe_int(p.get("seat"), -99) == _safe_int(seat, 0):
                my_id = p.get("bot_id")
                break
        model = _build_opp_model(game_state.get("match_action_log", []), my_id)
        street = str(game_state.get("street", "preflop"))
        if street == "preflop" or not (game_state.get("community_cards") or []):
            action = _decide_preflop(game_state, model, deadline)
        else:
            action = _decide_postflop(game_state, deadline, model)
        if not isinstance(action, dict):
            return _fold_or_check(game_state)
        act = str(action.get("action", "")).lower()
        if act == "raise":
            return _legal_raise(game_state, action.get("amount", game_state.get("min_raise_to", 0)),
                                max_stack_fraction=1.0, abs_cap=None)
        if act in ("fold", "check", "call", "all_in"):
            if act == "fold":
                return _fold_or_check(game_state)
            if act == "check":
                return {"action": "check"} if _can_check(game_state) else {"action": "call"}
            return {"action": act}
        return _fold_or_check(game_state)
    except Exception:
        _LOG.exception("Decision failed")
        try:
            return _fold_or_check(game_state)
        except Exception:
            return {"action": "fold"}
