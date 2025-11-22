# main.py

import argparse
import sys
import json
import pandas as pd
import config

from config import DEFAULT_RISK_PERCENT, INITIAL_BALANCE, DEFAULT_PAIRS, DEFAULT_STRATEGY_NAME, STRATEGIES, STRATEGY_INFO, STRATEGY_MAGIC_NUMBERS, DEFAULT_MAGIC_NUMBER
from utils import log, to_serializable, safe_print
from strategy_factory import get_strategy # Импортируем фабрику
from backtest import HunterBacktester # <-- ВНИМАНИЕ: Пока используем старый бэктестер, см. ниже
from strategy import fetch_data_for_pair # fetch_data_for_pair всё ещё нужен


def safe_print_custom_help():
    """Выводит кастомную справку."""
    safe_print("🎯 Forex Strategy Runner")
    safe_print("="*60)
    safe_print("Доступные стратегии:")
    for key, class_name in STRATEGIES.items():
        info = STRATEGY_INFO.get(key, {})
        display_name = info.get('name', class_name)
        description = info.get('description', 'Нет описания.')
        frequency = info.get('run_frequency', 'Частота запуска не указана.')
        safe_print(f"  - {key}: {display_name}")
        safe_print(f"    Описание: {description}")
        safe_print(f"    Рекомендуемая частота запуска: {frequency}")
        safe_print()
    safe_print("Примеры команд:")
    safe_print("  # Запустить бэктест с Hunter стратегией на 10 днях")
    safe_print("  python main.py --backtest --days 10 --tf H1 --strategy hunter")
    safe_print("\n  # Запустить live-торговлю с EMA Scalp стратегией")
    safe_print("  python main.py --tf H1 --strategy ema_scalp --pairs EURUSD,GBPUSD")
    safe_print("\n  # Получить справку по всем аргументам")
    safe_print("  python main.py --help")
    safe_print("="*60)


def main():
    # Проверяем, если нет аргументов (или только 'main.py'), выводим справку
    if len(sys.argv) == 1:
        safe_print_custom_help()
        sys.exit(0)

    p = argparse.ArgumentParser(
        description='Forex Strategy Runner',
        # Отключаем стандартную справку, чтобы управлять выводом вручную
        add_help=False
    )
    p.add_argument('-h', '--help', action='help', help='Показать это сообщение и выйти')
    p.add_argument('--risk', type=float, default=DEFAULT_RISK_PERCENT)
    p.add_argument('--backtest', action='store_true')
    p.add_argument('--days', type=int, default=30)
    p.add_argument('--tf', type=str, default='H1')
    p.add_argument('--pairs', type=str, default=None)
    p.add_argument('--debug', type=int, default=1)
    p.add_argument('--out', type=str, default='signals.json')
    # --- НОВОЕ ---
    p.add_argument('--strategy', type=str, default=DEFAULT_STRATEGY_NAME, choices=list(config.STRATEGIES.keys()))
    # ----------------
    args = p.parse_args()

    global DEBUG
    DEBUG = args.debug
    import utils
    utils.DEBUG = args.debug

    # --- НОВОЕ ---
    try:
        strategy_instance = get_strategy(args.strategy)
    except ValueError as e:
        log(f"❌ {e}", 1, 'red')
        sys.exit(1)
    # ----------------

    tf = args.tf.upper()
    # --- НОВОЕ ---
    log(f"🚀 Загружена стратегия: {strategy_instance.name()}", 1, 'cyan')
    # ----------------
    if tf != 'H1':
        log("⚠️ Работает ТОЛЬКО на H1", 1, 'yellow')

    pairs = [p.strip() for p in (args.pairs.split(',') if args.pairs else DEFAULT_PAIRS)]
    results = []

    log(f"\n🚀 СТРАТЕГИЯ: {strategy_instance.name()} | TF: {tf} | Risk: {args.risk}%", 1, 'cyan')

    if args.backtest:
        # --- ВНИМАНИЕ ---
        # Старый бэктестер жёстко привязан к Hunter. Его нужно обновить.
        # Пока оставим как есть, но ниже будет обновлённый бэктестер.
        log(f"\n📊 Backtest: {args.days} дней", 1, 'cyan')
        data_dict = {}
        for pair in pairs:
            df, err = fetch_data_for_pair(pair, tf='H1', days_back=args.days + 2)
            if df is not None and len(df) >= 40:
                end = df.index[-1]
                start = end - pd.Timedelta(days=args.days)
                df_recent = df[df.index >= start]
                if len(df_recent) < 30:
                    continue
                data_dict[pair] = df_recent
                safe_print(f"✅ {pair}: {len(df_recent)} баров")
            else:
                safe_print(f"❌ {pair}: {err}")

        if not data_dict:
            safe_print("❌ Нет данных")
            return

        # --- ИСПОЛЬЗУЕМ СТРАТЕГИЮ В БЭКТЕСТЕ ---
        # Нужно обновить HunterBacktester, чтобы он принимал стратегию
        # Пока используем старый, но с новой стратегией внутри (требует обновления)
        bt = HunterBacktester(
            initial_balance=INITIAL_BALANCE,
            risk_percent=args.risk,
            tf='H1',
            debug=args.debug >= 1,
            strategy=strategy_instance # <-- Передаём стратегию в бэктестер
        )
        bt.run(data_dict, tf='H1')

        summary = bt.summary()
        if "error" in summary:
            log(f"❌ {summary['error']}", 1, 'red')
            return

        safe_print('\n' + '='*60)
        safe_print(f'📈 {strategy_instance.name()} Strategy — {tf} | {args.days} дней')
        safe_print('='*60)
        safe_print(f"Сделок: {summary['total_trades']} | Win: {summary['win_rate']:.1f}%")
        safe_print(f"Прибыль: {summary['profit_percent']:+.1f}% ({summary['total_profit']:+.0f} $)")
        safe_print(f"Просадка: {summary['max_drawdown_percent']:.1f}% | Профактор: {summary['profit_factor']:.2f}")
        safe_print(f"SL={summary['sl_pips']} п, TP={summary['tp_pips']} п | Сред. +{summary['avg_gain']}, -{summary['avg_loss']}")

        bt.save_report()
        bt.plot_equity_curve()

        return

    # Live mode
    for pair in pairs:
        df, _ = fetch_data_for_pair(pair, tf='H1', days_back=5)
        if df is None or len(df) < 30:
            continue
        # --- ИСПОЛЬЗУЕМ СТРАТЕГИЮ ---
        decision, details = strategy_instance.generate_signal(df, pair, tf='H1')
        if decision:
            msg = f"{pair}: {decision} @ {details['price']:.5f} SL={details['sl']:.5f} TP={details['tp']:.5f}"
            log(msg, 1, 'green')
            results.append({'pair': pair, 'decision': decision, 'details': to_serializable(details)})
            # --- ИЗМЕНЕНО: Передаём magic_number в open_mt5_order ---
            try:
                # Импортируем функцию внутри блока, чтобы не требовалась, если MT5 не используется
                from mt5_bridge import open_mt5_order
                # Получаем magic_number из config
                magic_num = STRATEGY_MAGIC_NUMBERS.get(args.strategy, DEFAULT_MAGIC_NUMBER)
                # Передаём strategy_instance.name() и magic_num
                success = open_mt5_order(pair, decision, details['price'], details['sl'], details['tp'], strategy_instance.name(), magic_num)
                if success:
                    log(f"✅ Ордер для {pair} ({decision}) успешно отправлен в MT5. (Magic: {magic_num})", 1, 'green')
                else:
                    log(f"❌ Ошибка отправки ордера для {pair}.", 1, 'red')
            except ImportError:
                log("⚠️ MT5 Bridge не найден или не установлен. Ордер не отправлен.", 1, 'yellow')
            except Exception as e:
                log(f"❌ Ошибка при отправке ордера для {pair}: {e}", 1, 'red')
            # ---
        else:
            log(f"{pair}: {details}", 2, 'yellow')

    safe_print('\n' + '='*60)
    safe_print(f'🎯 {strategy_instance.name()} Signals ({tf})')
    safe_print('='*60)
    if not results:
        safe_print('⏸️ Нет сигналов')
    else:
        for r in results:
            c = 'green' if r['decision'] == 'BUY' else 'red'
            d = r['details']
            safe_print(f"{r['pair']:<10} {r['decision']:<6} @ {d['price']:.5f} SL={d['sl']:.5f} TP={d['tp']:.5f}")

    try:
        with open(args.out, 'w') as f:
            json.dump(results, f, indent=2)
        log(f"💾 {args.out}", 1, 'cyan')
    except Exception as e:
        log(f"❌ {e}", 1, 'red')


if __name__ == '__main__':
    main()