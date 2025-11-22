# utils.py

import sys

DEBUG = 1

COL = {
    'red': '\033[91m',
    'green': '\033[92m',
    'yellow': '\033[93m',
    'blue': '\033[94m',
    'cyan': '\033[96m',
    'reset': '\033[0m'
}

def safe_print(*args, sep=' ', end='\n', file=None, flush=False):
    """
    Безопасная версия print, обрабатывающая юникод.
    Всегда использует sys.stdout.buffer.write для избежания sys.stdout.encoding.
    """
    if file is None:
        file = sys.stdout

    # Собираем строку для вывода, как это делает обычный print
    output_str = sep.join(str(arg) for arg in args) + end

    # Пытаемся закодировать строку в UTF-8, заменяя проблемные символы
    try:
        # sys.stdout.buffer.write() позволяет писать байты напрямую
        # encode('utf-8', errors='replace') заменяет проблемные символы на ?
        file.buffer.write(output_str.encode('utf-8', errors='replace'))
        # sys.stdout.buffer.write() не добавляет символ новой строки, делаем это вручную
        # (но мы уже добавили end в output_str)
        # Сбрасываем буфер, чтобы сразу увидеть вывод
        if flush:
            file.flush()
    except (UnicodeError, AttributeError):
        # Если file не имеет buffer (редко), используем резервный способ
        # или если возникла другая ошибка при записи
        try:
            # Используем print, но с очищенной строкой
            safe_output = output_str.encode('utf-8', errors='replace').decode('utf-8')
            print(safe_output, end='', file=file, flush=flush) # flush делается вручную
            if flush:
                file.flush()
        except Exception:
            # Если ничего не помогает, выводим простую строку
            print("[SAFE_PRINT] Message could not be printed due to encoding issues.", file=file, flush=flush)


def log(msg, level=1, color=None):
    if DEBUG >= level:
        # Выбираем префикс
        prefix = "🔍" if level == 2 else "📌"
        # Формируем сообщение
        full_msg = f"{prefix} {msg}"
        # Применяем цвет, если указан
        if color and color in COL:
            full_msg = COL[color] + full_msg + COL['reset']

        # Пытаемся напечатать, используя UTF-8 и обрабатывая ошибки
        try:
            # sys.stdout.buffer.write() позволяет писать байты напрямую
            # encode('utf-8', errors='replace') заменяет проблемные символы на ?
            sys.stdout.buffer.write(full_msg.encode('utf-8', errors='replace'))
            # sys.stdout.buffer.write() не добавляет символ новой строки, делаем это вручную
            sys.stdout.buffer.write(b'\n')
            # Сбрасываем буфер, чтобы сразу увидеть вывод
            sys.stdout.flush()
        except UnicodeError:
            # Резервный способ: используем safe_print
            safe_print(f"{prefix} {msg}")

def to_serializable(obj):
    import json
    return json.loads(json.dumps(obj, default=str))