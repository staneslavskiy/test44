# ema_scalp_strategy.py

import pandas as pd
from config import SL_PIPS, TP_PIPS # Используем стандартные SL/TP из config
from strategy_interface import Strategy # Импортируем интерфейс
from strategy import is_jpy_pair, pip_size_for_pair # Импортируем вспомогательные функции из старой стратегии
from utils import log # Импортируем log, если нужно


class EMAScalpStrategy(Strategy):
    """
    Скальпинговая стратегия на основе EMA(9).
    BUY: цена закрытия > EMA(9)
    SELL: цена закрытия < EMA(9)
    """

    def name(self):
        return "EMA Scalp"

    def generate_signal(self, df: pd.DataFrame, pair: str, tf: str) -> tuple:
        # Требуем хотя бы 15 баров для EMA(9)
        if len(df) < 15:
            return None, "need ≥15 bars"

        df = df.copy()
        df['ema9'] = df['close'].ewm(span=9, adjust=False).mean()

        # Берём последний закрытый бар [-1]
        c_curr = df.iloc[-1]

        pip = pip_size_for_pair(pair)

        # Условия сигнала
        ema_value = c_curr['ema9']
        close_price = c_curr['close']

        if close_price > ema_value:
            # BUY
            entry = close_price # Вход по цене закрытия
            sl = entry - SL_PIPS * pip
            tp = entry + TP_PIPS * pip
            return 'BUY', {
                'price': round(entry, 5),
                'sl': round(sl, 5),
                'tp': round(tp, 5),
                'ema9': round(ema_value, 5),
            }

        elif close_price < ema_value:
            # SELL
            entry = close_price
            sl = entry + SL_PIPS * pip
            tp = entry - TP_PIPS * pip
            return 'SELL', {
                'price': round(entry, 5),
                'sl': round(sl, 5),
                'tp': round(tp, 5),
                'ema9': round(ema_value, 5),
            }

        return None, "no signal"