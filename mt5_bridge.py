# mt5_bridge.py

import time
import MetaTrader5 as mt5

from config import MIN_LOT_SIZE, MAX_LOT_SIZE, DEFAULT_MAGIC_NUMBER, STRATEGY_MAGIC_NUMBERS
from utils import log, COL

def initialize_mt5():
    if not mt5.initialize():
        log(f"❌ MT5: не удалось подключиться: {mt5.last_error()}", 1, 'red')
        return False
    return True

def close_existing_pending_orders(pair, magic_number):
    if not initialize_mt5():
        return False
    base = pair.replace("/", "").upper()
    candidates = [base, base + "rfd", base + "m", base + ".R"]
    symbol = None
    for cand in candidates:
        if mt5.symbol_select(cand, True):
            info = mt5.symbol_info(cand)
            if info and info.visible and info.trade_mode != 2:
                symbol = cand
                break
    if not symbol:
        mt5.shutdown()
        return True
    orders = mt5.orders_get(symbol=symbol)
    removed = 0
    if orders is None: orders = []
    elif not isinstance(orders, (list, tuple)): orders = [orders]
    for order in orders:
        # --- ИЗМЕНЕНО: Проверяем magic_number ---
        if order.magic == magic_number and order.type in [
            mt5.ORDER_TYPE_BUY_LIMIT, mt5.ORDER_TYPE_SELL_LIMIT,
            mt5.ORDER_TYPE_BUY_STOP, mt5.ORDER_TYPE_SELL_STOP
        ]:
            request = {"action": mt5.TRADE_ACTION_REMOVE, "order": order.ticket}
            result = mt5.order_send(request)
            if result.retcode == mt5.TRADE_RETCODE_DONE:
                removed += 1
    mt5.shutdown()
    if removed > 0:
        log(f"CloseOperation: удалено {removed} отложенных ордеров по {pair} для magic {magic_number}", 1, 'cyan')
    return True

# --- ИЗМЕНЕНО: Добавлен аргумент magic_number ---
def open_mt5_order(pair, decision, signal_price, sl, tp1, strategy_name="Unknown", magic_number=DEFAULT_MAGIC_NUMBER):
    # --- ИЗМЕНЕНО: Вызываем close_existing с конкретным magic_number ---
    if not close_existing_pending_orders(pair, magic_number):
        return False
    if not initialize_mt5():
        return False
    base = pair.replace("/", "").upper()
    candidates = [base, base + "rfd", base + "m", base + ".R"]
    symbol = None
    for cand in candidates:
        if mt5.symbol_select(cand, True):
            info = mt5.symbol_info(cand)
            if info and info.visible and info.trade_mode != 2:
                symbol = cand
                break
    if not symbol:
        mt5.shutdown()
        return False
    min_lot = mt5.symbol_info(symbol).volume_min
    lot_step = mt5.symbol_info(symbol).volume_step
    lot = max(MIN_LOT_SIZE, min_lot)
    lot = round(lot / lot_step) * lot_step
    lot = min(lot, MAX_LOT_SIZE)
    tick = mt5.symbol_info_tick(symbol)
    if not tick:
        mt5.shutdown()
        return False
    min_dist_points = 10
    point = mt5.symbol_info(symbol).point
    min_dist = min_dist_points * point
    if decision == "BUY":
        if signal_price <= tick.ask - min_dist:
            order_type = mt5.ORDER_TYPE_BUY_LIMIT
            price = signal_price
        else:
            price = tick.ask + min_dist
            order_type = mt5.ORDER_TYPE_BUY_STOP
    else:
        if signal_price >= tick.bid + min_dist:
            order_type = mt5.ORDER_TYPE_SELL_LIMIT
            price = signal_price
        else:
            price = tick.bid - min_dist
            order_type = mt5.ORDER_TYPE_SELL_STOP
    if order_type in [mt5.ORDER_TYPE_BUY_LIMIT, mt5.ORDER_TYPE_BUY_STOP]:
        sl = min(sl, price - min_dist)
        tp1 = max(tp1, price + min_dist)
    else:
        sl = max(sl, price + min_dist)
        tp1 = min(tp1, price - min_dist)
    request = {
        "action": mt5.TRADE_ACTION_PENDING,
        "symbol": symbol,
        "volume": lot,
        "type": order_type,
        "price": price,
        "sl": sl,
        "tp": tp1,
        "deviation": 20,
        # --- ИЗМЕНЕНО: Используем переданный magic_number ---
        "magic": magic_number,
        # ---
        "comment": f"{strategy_name} {decision}",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_FOK,
    }
    result = mt5.order_send(request)
    mt5.shutdown()
    if result is None:
        log("❌ MT5: order_send() = None", 1, 'red')
        return False
    if result.retcode == mt5.TRADE_RETCODE_DONE:
        log(f"✅ MT5: ордер #{result.order} выставлен! (Magic: {magic_number})", 1, 'green')
        return True
    else:
        log(f"❌ MT5: {result.retcode} — {result.comment}", 1, 'red')
        return False