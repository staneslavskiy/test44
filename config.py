# config.py

# Добавление всех (предполагаемых) 41 валютной пары Альфа-Форекс
SYMBOL_MAP = {
    # Majors
    "EURUSD": ["EURUSD=X"],
    "GBPUSD": ["GBPUSD=X"],
    "USDJPY": ["USDJPY=X"],
    "USDCHF": ["USDCHF=X"],
    "USDCAD": ["USDCAD=X"],
    "AUDUSD": ["AUDUSD=X"],
    "NZDUSD": ["NZDUSD=X"],
    # ... (остальные пары по вашему усмотрению)
}

# Список пар по умолчанию
DEFAULT_PAIRS = [
    "EURUSD", "GBPUSD", "USDJPY",
    "USDCHF", "USDCAD", "AUDUSD", "NZDUSD",
    # ...
]

DEFAULT_RISK_PERCENT = 1.0
INITIAL_BALANCE = 10000.0
COMMISSION_PER_TRADE = 0.5  # USD

# Hunter params
SL_PIPS = 20
TP_PIPS = 40
EMA_PERIOD = 20
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9

# Session filter (UTC): 6:00–15:00 (≈ Moscow 9:00–18:00)
SESSION_START_HOUR = 0
SESSION_END_HOUR = 23

# MT5 Bridge settings
MAGIC_NUMBER = 197308
MIN_LOT_SIZE = 0.01
MAX_LOT_SIZE = 0.01


# --- НОВОЕ ---
# Словарь MAGIC_NUMBER для каждой стратегии
STRATEGY_MAGIC_NUMBERS = {
    'hunter': 19730801, # Пример уникального номера для Hunter
    'ema_scalp': 19730802, # Пример уникального номера для EMA Scalp
    'macd_trend_filter': 19730803, # Пример уникального номера для MACD Trend Filter
    # Добавьте сюда новые стратегии и их уникальные номера
}
# Значение по умолчанию, если стратегия не найдена (например, для обратной совместимости)
DEFAULT_MAGIC_NUMBER = 197308
# ----------------


# --- НОВОЕ ---
# Словарь доступных стратегий
STRATEGIES = {
    'hunter': 'HunterStrategy',
    'ema_scalp': 'EMAScalpStrategy'
}

# Информация о стратегиях
STRATEGY_INFO = {
    'hunter': {
        'name': 'Hunter',
        'description': 'Трендовый брейк-аут на H1 с EMA и MACD.',
        'timeframe': 'H1',
        'run_frequency': 'Раз в час (рекомендуется проверять каждый час в торговые часы).'
    },
    'ema_scalp': {
        'name': 'EMA Scalp',
        'description': 'Скальпинг на основе EMA(9).',
        'timeframe': 'H1',
        'run_frequency': 'Раз в 15-30 минут (или чаще, в зависимости от волатильности).'
    }
}
# Выбранная стратегия по умолчанию
DEFAULT_STRATEGY_NAME = 'hunter'
# ----------------