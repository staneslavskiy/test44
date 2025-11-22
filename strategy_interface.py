# strategy_interface.py

from abc import ABC, abstractmethod
import pandas as pd

class Strategy(ABC):
    """Абстрактный базовый класс для стратегий."""

    @abstractmethod
    def generate_signal(self, df: pd.DataFrame, pair: str, tf: str) -> tuple:
        """
        Генерирует сигнал для пары на основе данных.

        Args:
            df (pd.DataFrame): DataFrame с OHLC данными, индекс - datetime.
            pair (str): Валютная пара (например, 'EURUSD').
            tf (str): Таймфрейм ('H1', 'H4', 'D1').

        Returns:
            tuple: (решение: str ('BUY'/'SELL'/None), детали: dict/str).
                   Если решение None, детали - причина.
        """
        pass

    @abstractmethod
    def name(self) -> str:
        """
        Возвращает имя стратегии.
        """
        pass