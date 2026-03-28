from datamodel import Listing, Observation, Order, OrderDepth, Trade, TradingState
from typing import Any, List
import json


class Logger:
    def __init__(self) -> None:
        self.logs = ""
        self.max_log_length = 3750

    def print(self, *objects: Any, sep: str = " ", end: str = "\n") -> None:
        self.logs += sep.join(map(str, objects)) + end

    def flush(self, state: TradingState, orders: dict[str, list[Order]], conversions: int, trader_data: str) -> None:
        base_length = len(self.to_json([
            self.compress_state(state, ""),
            self.compress_orders(orders),
            conversions, "", "",
        ]))
        max_item_length = (self.max_log_length - base_length) // 3
        print(self.to_json([
            self.compress_state(state, self.truncate(state.traderData, max_item_length)),
            self.compress_orders(orders),
            conversions,
            self.truncate(trader_data, max_item_length),
            self.truncate(self.logs, max_item_length),
        ]))
        self.logs = ""

    def compress_state(self, state: TradingState, trader_data: str) -> list[Any]:
        return [
            state.timestamp, trader_data,
            self.compress_listings(state.listings),
            self.compress_order_depths(state.order_depths),
            self.compress_trades(state.own_trades),
            self.compress_trades(state.market_trades),
            state.position,
            self.compress_observations(state.observations),
        ]

    def compress_listings(self, listings: dict[str, Listing]) -> list[list[Any]]:
        return [[l.symbol, l.product, l.denomination] for l in listings.values()]

    def compress_order_depths(self, order_depths: dict[str, OrderDepth]) -> list[list[Any]]:
        return [[s, od.buy_orders, od.sell_orders] for s, od in order_depths.items()]

    def compress_trades(self, trades: dict[str, list[Trade]]) -> list[list[Any]]:
        return [[t.symbol, t.price, t.quantity, t.buyer, t.seller, t.timestamp]
                for arr in trades.values() for t in arr]

    def compress_observations(self, observations: Observation) -> list[Any]:
        conv = {p: [o.bidPrice, o.askPrice, o.transportFees, o.exportTariff,
                    o.importTariff, o.sugarPrice, o.sunlightIndex]
                for p, o in observations.conversionObservations.items()}
        return [observations.plainValueObservations, conv]

    def compress_orders(self, orders: dict[str, list[Order]]) -> list[list[Any]]:
        return [[o.symbol, o.price, o.quantity] for arr in orders.values() for o in arr]

    def to_json(self, value: Any) -> str:
        return json.dumps(value, separators=(",", ":"))

    def truncate(self, value: str, max_length: int) -> str:
        return value if len(value) <= max_length else value[:max_length - 3] + "..."


logger = Logger()


POSITION_LIMITS = {
    "EMERALDS": 10,
    "TOMATOES": 10,
}

FAIR_VALUES = {
    "EMERALDS": 10000,
}


class Trader:
    def run(self, state: TradingState):
        result = {}
        debug_metrics: dict[str, dict[str, Any]] = {}

        for product, order_depth in state.order_depths.items():
            orders: List[Order] = []
            position = state.position.get(product, 0)
            limit = POSITION_LIMITS.get(product, 10)
            action_tags: list[str] = []

            if product in FAIR_VALUES:
                fair_value = FAIR_VALUES[product]
            else:
                best_bid = max(order_depth.buy_orders.keys()) if order_depth.buy_orders else None
                best_ask = min(order_depth.sell_orders.keys()) if order_depth.sell_orders else None
                if best_bid is None or best_ask is None:
                    continue
                fair_value = (best_bid + best_ask) / 2

            best_bid = max(order_depth.buy_orders.keys()) if order_depth.buy_orders else None
            best_ask = min(order_depth.sell_orders.keys()) if order_depth.sell_orders else None
            mid = ((best_bid + best_ask) / 2) if best_bid is not None and best_ask is not None else fair_value

            # Take profitable orders from the book
            if best_ask is not None and best_ask < fair_value:
                buy_capacity = limit - position
                if buy_capacity > 0:
                    vol = min(buy_capacity, abs(order_depth.sell_orders[best_ask]))
                    orders.append(Order(product, best_ask, vol))
                    action_tags.append("TAKE_ASK")

            if best_bid is not None and best_bid > fair_value:
                sell_capacity = limit + position
                if sell_capacity > 0:
                    vol = min(sell_capacity, order_depth.buy_orders[best_bid])
                    orders.append(Order(product, best_bid, -vol))
                    action_tags.append("TAKE_BID")

            # Market make around fair value
            mm_buy_price = int(fair_value) - 1
            mm_sell_price = int(fair_value) + 1
            buy_capacity = limit - position
            sell_capacity = limit + position

            if buy_capacity > 0:
                orders.append(Order(product, mm_buy_price, buy_capacity))
                action_tags.append("MAKE_BID")
            if sell_capacity > 0:
                orders.append(Order(product, mm_sell_price, -sell_capacity))
                action_tags.append("MAKE_ASK")

            result[product] = orders
            debug_metrics[product] = {
                "fair_value": float(fair_value),
                "best_bid": best_bid,
                "best_ask": best_ask,
                "mid": float(mid) if mid is not None else None,
                "selected_bid_quote": mm_buy_price,
                "selected_ask_quote": mm_sell_price,
                "target_position": 0,
                "current_position": position,
                "buy_capacity": buy_capacity,
                "sell_capacity": sell_capacity,
                "actions": action_tags,
            }

        conversions = 0
        trader_data = json.dumps({"v": 1, "metrics": debug_metrics}, separators=(",", ":"))
        logger.flush(state, result, conversions, trader_data)
        return result, conversions, trader_data
