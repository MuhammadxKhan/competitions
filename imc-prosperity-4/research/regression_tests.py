import importlib.util
import sys
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


class Order:
    def __init__(self, symbol, price, quantity):
        self.symbol = symbol
        self.price = price
        self.quantity = quantity


def load_strategy(name):
    model = ModuleType("datamodel")
    model.Order = Order
    model.OrderDepth = SimpleNamespace
    model.TradingState = SimpleNamespace

    spec = importlib.util.spec_from_file_location(name, ROOT / "src" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)

    with patch.dict(sys.modules, {"datamodel": model}):
        spec.loader.exec_module(module)

    return module


r5 = load_strategy("trader")
r4 = load_strategy("round4")


def depth(mid):
    return SimpleNamespace(
        buy_orders={mid - 1: 30},
        sell_orders={mid + 1: -30}
    )


def orders(values):
    return [(o.price, o.quantity) for o in values]


class Round5Tests(unittest.TestCase):
    def test_calibration_invariants(self):
        groups = list(r5.PRODUCT_GROUPS.values())
        products = [p for group in groups for p in group]

        self.assertEqual(len(groups), 10)
        self.assertTrue(all(len(g) == 5 for g in groups))
        self.assertEqual(len(set(products)), 50)
        self.assertEqual(set(products), set(r5.FAIR_OFFSET))
        self.assertEqual(len(r5.SIGNAL_THRESHOLD), 44)
        self.assertTrue(set(r5.SIGNAL_THRESHOLD) <= set(products))

        for group in groups:
            self.assertAlmostEqual(
                sum(r5.FAIR_OFFSET[p] for p in group),
                0., places=5
            )

    def test_execution_and_limits(self):
        trader = r5.Trader()
        book = SimpleNamespace(
            buy_orders={98: 30, 99: 3},
            sell_orders={102: -30, 101: -4}
        )

        self.assertEqual(
            orders(trader._orders_to_target("X", book, -10, 99)),
            [(101, 4), (102, 16)]
        )
        self.assertEqual(
            orders(trader._orders_to_target("X", book, 10, -99)),
            [(99, -3), (98, -17)]
        )
        self.assertEqual(
            orders(trader._orders_to_target("X", depth(100), 10, 10)),
            []
        )

        book.sell_orders = {101: -2}
        self.assertEqual(
            orders(trader._orders_to_target("X", book, 0, 10)),
            [(101, 2)]
        )

    def test_signal_and_missing_book(self):
        group = next(iter(r5.PRODUCT_GROUPS.values()))
        p = group[0]
        trader = r5.Trader()

        with patch.object(r5, "FAIR_OFFSET", dict.fromkeys(group, 0)), \
                patch.object(r5, "SIGNAL_THRESHOLD", {p: 10}):

            for mid, expected in [(125, -10), (75, 10), (112.5, 0), (100, 0)]:
                books = {x: depth(100) for x in group}
                books[p] = depth(mid)
                state = SimpleNamespace(order_depths=books, position={})

                result, conversions, _ = trader.run(state)

                self.assertEqual(
                    sum(o.quantity for o in result.get(p, [])),
                    expected
                )
                self.assertEqual(conversions, 0)

            state.position = {p: 7}
            self.assertEqual(trader.run(state)[0], {})

            books[p] = depth(125)
            del books[group[1]]
            self.assertEqual(trader.run(state)[0], {})


class Round4Tests(unittest.TestCase):
    def test_anchor(self):
        trader = r4.Trader()
        self.assertEqual(trader.ve_fair(), 5249.)

        trader.update_ve(5300.)
        self.assertAlmostEqual(
            trader.ve_fair(),
            .65 * 5249 + .35 * 5300
        )

    def test_clip_and_position_limits(self):
        trader = r4.Trader()
        p = trader.VE
        book = SimpleNamespace(
            buy_orders={99: 100},
            sell_orders={101: -100}
        )
        state = SimpleNamespace(
            order_depths={p: book},
            position={p: 190}
        )

        out = {}
        trader.take_towards(state, out, p, 100)
        self.assertEqual(orders(out[p]), [(101, 10)])

        out = {}
        state.position[p] = 0
        trader.take_towards(state, out, p, -100)
        self.assertEqual(orders(out[p]), [(99, -35)])

    def test_hydrogel_inventory_cap(self):
        trader = r4.Trader()
        p = trader.HGP

        state = SimpleNamespace(
            order_depths={p: depth(100)},
            position={p: 200}
        )

        out = {}
        trader.trade_hydrogel(state, out)

        self.assertTrue(out[p])
        self.assertTrue(all(o.quantity < 0 for o in out[p]))


if __name__ == "__main__":
    unittest.main()
