from datamodel import Order, TradingState
from typing import Dict, List, Optional


class Trader:
    VE = "VELVETFRUIT_EXTRACT"
    HGP = "HYDROGEL_PACK"

    LIMITS = {
        HGP: 200,
        VE: 200,
        "VEV_4000": 300,
        "VEV_4500": 300,
        "VEV_5000": 300,
        "VEV_5100": 300,
        "VEV_5200": 300,
        "VEV_5300": 300,
        "VEV_5400": 300,
        "VEV_5500": 300,
        "VEV_6000": 300,
        "VEV_6500": 300,
    }

    STRIKES = {
        "VEV_5200": 5200,
        "VEV_5300": 5300,
        "VEV_5400": 5400,
        "VEV_5500": 5500,
    }

    STATIC_ANCHOR = 5249.0
    STATIC_W = 0.65
    FAST_W = 0.10
    SLOW_W = 0.25
    FAST_ALPHA = 2.0 / 51.0
    SLOW_ALPHA = 2.0 / 501.0

    DELTA_TRIGGER = 25.0
    DELTA_COVER_DEV = -15.0
    VE_BULLISH_STOP = -22.0
    COVER_TV_FRAC = 0.35

    TV_THRESH = {
        "VEV_5200": 30.0,
        "VEV_5300": 34.0,
        "VEV_5400": 12.0,
        "VEV_5500": 4.5,
    }

    THETA_TARGETS = {
        "VEV_5200": -300,
        "VEV_5300": -300,
        "VEV_5400": -300,
        "VEV_5500": -240,
    }

    DELTA_TARGETS = {
        VE: -200,
        "VEV_5000": -300,
        "VEV_5100": -300,
        "VEV_5200": -300,
    }

    DEEP_STATIC_TRIGGER = 40.0
    DEEP_STATIC_COVER = 5.0
    DEEP_TARGETS = {
        "VEV_4000": -100,
        "VEV_4500": -100,
    }

    MAX_CLIP = 35

    HGP_ALPHA = 2.0 / 251.0
    HGP_WIDTH = 9
    HGP_SIZE = 8
    HGP_INV_SKEW = 0.07

    def __init__(self):
        self.fast_ve: Optional[float] = None
        self.slow_ve: Optional[float] = None
        self.hgp_fair: Optional[float] = None
        self.deep_disabled = False

    def run(self, state: TradingState):
        orders: Dict[str, List[Order]] = {}
        ve = self.mid(state, self.VE)
        if ve is not None:
            self.update_ve(ve)
            fair = self.ve_fair()
            self.trade_to_targets(state, orders, self.targets(state, ve, ve - fair))
        self.trade_hydrogel(state, orders)
        return orders, 0, ""

    def update_ve(self, mid: float) -> None:
        if self.fast_ve is None:
            self.fast_ve = mid
            self.slow_ve = mid
        else:
            self.fast_ve += self.FAST_ALPHA * (mid - self.fast_ve)
            self.slow_ve += self.SLOW_ALPHA * (mid - self.slow_ve)

    def ve_fair(self) -> float:
        fast = self.fast_ve if self.fast_ve is not None else self.STATIC_ANCHOR
        slow = self.slow_ve if self.slow_ve is not None else self.STATIC_ANCHOR
        return self.STATIC_W * self.STATIC_ANCHOR + self.FAST_W * fast + self.SLOW_W * slow

    def targets(self, state: TradingState, ve: float, dev: float) -> Dict[str, int]:
        targets: Dict[str, int] = {}
        for p, k in self.STRIKES.items():
            mid = self.mid(state, p)
            if mid is None:
                targets[p] = 0
                continue
            tv = mid - max(ve - k, 0.0)
            cur = state.position.get(p, 0)
            thresh = self.TV_THRESH[p]
            if dev < self.VE_BULLISH_STOP:
                targets[p] = min(0, cur) // 2 if cur < 0 else 0
            elif tv >= thresh:
                targets[p] = self.THETA_TARGETS[p]
            elif tv <= thresh * self.COVER_TV_FRAC:
                targets[p] = 0
            else:
                targets[p] = min(0, cur)

        if dev >= self.DELTA_TRIGGER:
            for p, t in self.DELTA_TARGETS.items():
                targets[p] = min(targets.get(p, 0), t)

        if ve - self.STATIC_ANCHOR >= self.DEEP_STATIC_TRIGGER and dev >= self.DELTA_TRIGGER and not self.deep_disabled:
            for p, t in self.DEEP_TARGETS.items():
                targets[p] = min(targets.get(p, 0), t)

        if ve - self.STATIC_ANCHOR <= self.DEEP_STATIC_COVER:
            had_deep = False
            for p in self.DEEP_TARGETS:
                if state.position.get(p, 0) < 0 or targets.get(p, 0) < 0:
                    targets[p] = 0
                    had_deep = True
            if had_deep:
                self.deep_disabled = True

        if dev <= self.DELTA_COVER_DEV:
            for p in [self.VE, "VEV_5000", "VEV_5100", "VEV_5200"]:
                if state.position.get(p, 0) < 0 or targets.get(p, 0) < 0:
                    targets[p] = 0

        return targets

    def trade_to_targets(self, state: TradingState, out: Dict[str, List[Order]], targets: Dict[str, int]) -> None:
        for p, target in targets.items():
            cur = state.position.get(p, 0)
            diff = target - cur
            if diff:
                self.take_towards(state, out, p, diff)

    def take_towards(self, state: TradingState, out: Dict[str, List[Order]], product: str, diff: int) -> None:
        od = state.order_depths.get(product)
        if od is None:
            return
        pos = state.position.get(product, 0)
        lim = self.LIMITS[product]
        if diff > 0 and od.sell_orders:
            px = min(od.sell_orders)
            qty = min(diff, -od.sell_orders[px], self.MAX_CLIP, lim - pos)
            if qty > 0:
                out.setdefault(product, []).append(Order(product, px, qty))
        elif diff < 0 and od.buy_orders:
            px = max(od.buy_orders)
            qty = min(-diff, od.buy_orders[px], self.MAX_CLIP, lim + pos)
            if qty > 0:
                out.setdefault(product, []).append(Order(product, px, -qty))

    def trade_hydrogel(self, state: TradingState, out: Dict[str, List[Order]]) -> None:
        mid = self.mid(state, self.HGP)
        od = state.order_depths.get(self.HGP)
        if mid is None or od is None or not od.buy_orders or not od.sell_orders:
            return
        if self.hgp_fair is None:
            self.hgp_fair = mid
        else:
            self.hgp_fair += self.HGP_ALPHA * (mid - self.hgp_fair)
        pos = state.position.get(self.HGP, 0)
        fair = self.hgp_fair - self.HGP_INV_SKEW * pos
        best_bid = max(od.buy_orders)
        best_ask = min(od.sell_orders)
        bid = min(int(round(fair - self.HGP_WIDTH)), best_bid + 1)
        ask = max(int(round(fair + self.HGP_WIDTH)), best_ask - 1)
        if bid < best_ask and pos < self.LIMITS[self.HGP]:
            out.setdefault(self.HGP, []).append(Order(self.HGP, bid, min(self.HGP_SIZE, self.LIMITS[self.HGP] - pos)))
        if ask > best_bid and pos > -self.LIMITS[self.HGP]:
            out.setdefault(self.HGP, []).append(Order(self.HGP, ask, -min(self.HGP_SIZE, self.LIMITS[self.HGP] + pos)))

    def mid(self, state: TradingState, product: str) -> Optional[float]:
        od = state.order_depths.get(product)
        if od is None or not od.buy_orders or not od.sell_orders:
            return None
        return (max(od.buy_orders) + min(od.sell_orders)) / 2.0
