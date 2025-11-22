# strategy.py

import yfinance as yf
import pandas as pd
import numpy as np
import time
from config import SYMBOL_MAP, EMA_PERIOD, MACD_FAST, MACD_SLOW, MACD_SIGNAL, SESSION_START_HOUR, SESSION_END_HOUR, SL_PIPS, TP_PIPS
from utils import log
from strategy_interface import Strategy # Импортируем интерфейс


class HunterStrategy(Strategy): # Наследуем от интерфейса
    """
    Hunter Strategy (H1)
    - EMA(20)
    - MACD(12,26,9): hist > 0 & hist > signal (bull); hist < 0 & hist < signal (bear)
    - Breakout: close[-1] > high[-2] (BUY) or close[-1] < low[-2] (SELL)
    - Time filter: UTC 6:00–15:00
    """

    def name(self):
        return "Hunter"

    def generate_signal(self, df: pd.DataFrame, pair: str, tf: str) -> tuple:
        if len(df) < 30:
            return None, "need ≥30 bars"

        df = df.copy()
        df['ema20'] = df['close'].ewm(span=EMA_PERIOD, adjust=False).mean()
        _, _, df['macd_hist'] = calculate_macd(df, MACD_FAST, MACD_SLOW, MACD_SIGNAL)

        # Берём последнюю **закрытую** свечу (индекс -2), т.к. на -1 ещё нет close в реальном времени
        # Но в backtest'е df уже содержит закрытые бары → последний бар — [-1]
        c_prev = df.iloc[-2]  # предыдущая свеча (для breakout)
        c_curr = df.iloc[-1]  # текущая (сигнальная) свеча

        # Фильтр времени (UTC)
        hour = c_curr.name.hour
        if not (SESSION_START_HOUR <= hour <= SESSION_END_HOUR):
            return None, f"time {hour}:00 UTC — outside session"

        pip = pip_size_for_pair(pair)

        # Индикаторы на момент закрытия c_curr
        ema_ok = c_curr['close'] > c_curr['ema20']
        ema_down = c_curr['close'] < c_curr['ema20']
        macd_hist = c_curr['macd_hist']

        # MACD: hist и её динамика
        hist_prev = df.iloc[-2]['macd_hist']
        macd_bull = (macd_hist > 0) and (macd_hist > hist_prev)
        macd_bear = (macd_hist < 0) and (macd_hist < hist_prev)

        # BUY: цена выше EMA, MACD растёт, закрытие выше максимума предыдущей свечи
        if ema_ok and macd_bull and c_curr['close'] > c_prev['high']:
            entry = c_curr['close']  # вход по закрытию сигнальной свечи (реально — по open следующей)
            sl = entry - SL_PIPS * pip
            tp = entry + TP_PIPS * pip
            return 'BUY', {
                'price': round(entry, 5),
                'sl': round(sl, 5),
                'tp': round(tp, 5),
                'ema20': round(c_curr['ema20'], 5),
                'macd_hist': round(macd_hist, 6),
                'break_high': round(c_prev['high'], 5)
            }

        # SELL: цена ниже EMA, MACD падает, закрытие ниже минимума предыдущей свечи
        if ema_down and macd_bear and c_curr['close'] < c_prev['low']:
            entry = c_curr['close']
            sl = entry + SL_PIPS * pip
            tp = entry - TP_PIPS * pip
            return 'SELL', {
                'price': round(entry, 5),
                'sl': round(sl, 5),
                'tp': round(tp, 5),
                'ema20': round(c_curr['ema20'], 5),
                'macd_hist': round(macd_hist, 6),
                'break_low': round(c_prev['low'], 5)
            }

        return None, "no signal"

# --- Вспомогательные функции остаются, но не являются частью интерфейса ---
def is_jpy_pair(pair):
    return "JPY" in pair.upper()

def pip_size_for_pair(pair):
    return 0.01 if is_jpy_pair(pair) else 0.0001

def calculate_macd(df, fast=12, slow=26, signal=9):
    df = df.copy()
    exp1 = df['close'].ewm(span=fast, adjust=False).mean()
    exp2 = df['close'].ewm(span=slow, adjust=False).mean()
    macd = exp1 - exp2
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    hist = macd - signal_line
    return macd, signal_line, hist

def fetch_data_for_pair(pair, tf='H1', days_back=15):
    if tf.upper() in ('D1', '1D'):
        period = f"{max(30, days_back)}d"
        interval = '1d'
    elif tf.upper() in ('H4', '4H'):
        period = f"{max(15, days_back//4)}d"
        interval = '4h'
    else:  # H1
        period = f"{max(10, days_back//24)}d"
        interval = '1h'

    tickers = SYMBOL_MAP.get(pair, [])
    if not tickers:
        log(f"Неизвестная пара: {pair}", 1, 'yellow')
        return None, "unknown pair"

    for ticker in tickers:
        try:
            df = yf.download(ticker, period=period, interval=interval,
                             auto_adjust=True, progress=False)
            if df.empty or len(df) < 50:
                continue
            if not all(c in df.columns for c in ['Open','High','Low','Close']):
                continue
            df = df[['Open','High','Low','Close']].copy()
            df.columns = ['open','high','low','close']
            df = df.astype(float)
            df.index = pd.to_datetime(df.index)
            return df, None
        except Exception as e:
            time.sleep(0.2)
    return None, "data error"
# ---