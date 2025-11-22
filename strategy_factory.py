# strategy_factory.py

from config import STRATEGIES
from strategy import HunterStrategy # Импортируем конкретную стратегию
from ema_scalp_strategy import EMAScalpStrategy # добавлена новая стратегия

def get_strategy(strategy_name: str):
    """
    Создаёт экземпляр стратегии по её имени.
    """
    strategy_class_name = STRATEGIES.get(strategy_name)
    if not strategy_class_name:
        raise ValueError(f"Неизвестная стратегия: {strategy_name}")

    if strategy_class_name == 'HunterStrategy':
        return HunterStrategy()
    elif strategy_class_name == 'EMAScalpStrategy': # <--- Добавляем новую проверку
        return EMAScalpStrategy()
    else:
        raise ValueError(f"Класс стратегии не найден: {strategy_class_name}")