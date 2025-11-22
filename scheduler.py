# scheduler.py

import schedule
import subprocess
import time
import logging
from datetime import datetime

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("scheduler.log", encoding='utf-8'), # Важно: указать кодировку для файла
        logging.StreamHandler() # Консольный обработчик может вызвать ошибки
    ]
)

def clean_string_for_logging(s):
    """Очищает строку от символов, которые могут вызвать проблемы при логировании в cp1251."""
    if not s:
        return s
    # Кодируем строку в UTF-8, игнорируя недопустимые символы, затем декодируем обратно
    # Это удаляет или заменяет проблемные символы
    return s.encode('utf-8', errors='replace').decode('utf-8')

def run_hunter():
    """Функция для запуска Hunter стратегии."""
    cmd = ["python", "main.py", "--tf", "H1", "--strategy", "hunter", "--pairs", "EURUSD,GBPUSD,USDJPY"] # Пример пар
    logging.info(f"Запуск Hunter стратегии: {' '.join(cmd)}")
    try:
        # --- ИЗМЕНЕНО: Добавлено encoding='utf-8' ---
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, encoding='utf-8') # Таймаут 5 минут
        if result.returncode == 0:
            # --- ИЗМЕНЕНО: Очищаем stdout перед логированием ---
            clean_stdout = clean_string_for_logging(result.stdout)
            logging.info(f"Hunter завершён успешно. STDOUT:\n{clean_stdout}")
        else:
            # --- ИЗМЕНЕНО: Очищаем stderr перед логированием ---
            clean_stderr = clean_string_for_logging(result.stderr)
            logging.error(f"Hunter завершился с ошибкой. STDERR:\n{clean_stderr}")
    except subprocess.TimeoutExpired:
        logging.error("Hunter: время выполнения превысило 5 минут.")
    except Exception as e:
        logging.error(f"Ошибка при запуске Hunter: {e}")

def run_ema_scalp():
    """Функция для запуска EMA Scalp стратегии."""
    cmd = ["python", "main.py", "--tf", "H1", "--strategy", "ema_scalp", "--pairs", "EURUSD,GBPUSD,USDJPY"] # Пример пар
    logging.info(f"Запуск EMA Scalp стратегии: {' '.join(cmd)}")
    try:
        # --- ИЗМЕНЕНО: Добавлено encoding='utf-8' ---
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, encoding='utf-8') # Таймаут 5 минут
        if result.returncode == 0:
            # --- ИЗМЕНЕНО: Очищаем stdout перед логированием ---
            clean_stdout = clean_string_for_logging(result.stdout)
            logging.info(f"EMA Scalp завершён успешно. STDOUT:\n{clean_stdout}")
        else:
            # --- ИЗМЕНЕНО: Очищаем stderr перед логированием ---
            clean_stderr = clean_string_for_logging(result.stderr)
            logging.error(f"EMA Scalp завершился с ошибкой. STDERR:\n{clean_stderr}")
    except subprocess.TimeoutExpired:
        logging.error("EMA Scalp: время выполнения превысило 5 минут.")
    except Exception as e:
        logging.error(f"Ошибка при запуске EMA Scalp: {e}")

def main():
    # Планирование задач
    # Запуск Hunter раз в час в 5 минут
    schedule.every().hour.at(":05").do(run_hunter)
    # Запуск EMA Scalp каждые 15 минут
    schedule.every(15).minutes.do(run_ema_scalp)

    logging.info("Планировщик запущен. Ожидание задач...")
    print("Планировщик запущен. Нажмите Ctrl+C для остановки.")

    # Бесконечный цикл для проверки задач
    while True:
        schedule.run_pending()
        time.sleep(1) # Проверяем каждую секунду

if __name__ == "__main__":
    main()