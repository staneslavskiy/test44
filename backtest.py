# backtest.py

import json
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from datetime import datetime
from config import INITIAL_BALANCE, COMMISSION_PER_TRADE
from strategy import is_jpy_pair
from utils import log


class Backtester:
    def __init__(self, initial_balance=10000.0, risk_percent=2.0, tf='H1', debug=True, strategy=None):
        if strategy is None:
            raise ValueError("Необходимо указать стратегию.")
        self.strategy = strategy
        self.balance = float(initial_balance)
        self.equity = float(initial_balance)
        self.trades = []
        self.open_positions = []
        self.risk_percent = risk_percent
        self.tf = tf.upper()
        self.debug = debug
        self.equity_history = [self.balance]
        self.commission = COMMISSION_PER_TRADE
        self.trade_markers = {}

    def pip_size(self, pair):
        return 0.01 if is_jpy_pair(pair) else 0.0001

    def calculate_lot(self, pair, sl_price, entry_price):
        risk_amount = self.balance * self.risk_percent * 0.01
        distance = abs(entry_price - sl_price)
        pip_sz = self.pip_size(pair)
        if distance < 1e-8:
            return 0.01
        pips = distance / pip_sz
        pip_value = 10.0  # стандарт
        lot = risk_amount / (pips * pip_value) if pips > 0 else 0.01
        return round(max(0.01, min(lot, 2.0)), 2)

    def check_positions(self, high, low, close, timestamp):
        closed = []
        for pos in self.open_positions[:]:
            pip_sz = self.pip_size(pos['pair'])
            exit_price = None

            if pos['type'] == 'BUY':
                if low <= pos['sl']:
                    exit_price = pos['sl']
                elif high >= pos['tp']:
                    exit_price = pos['tp']
            else:
                if high >= pos['sl']:
                    exit_price = pos['sl']
                elif low <= pos['tp']:
                    exit_price = pos['tp']

            if exit_price is not None:
                pips = (exit_price - pos['entry']) / pip_sz
                if pos['type'] == 'SELL':
                    pips = -pips
                profit = pips * 10.0 * pos['lot']
                profit -= self.commission
                self.balance += profit

                outcome = 'SL' if abs(exit_price - pos['sl']) < 1e-5 * pip_sz else 'TP'

                trade = {
                    'pair': pos['pair'],
                    'type': pos['type'],
                    'entry': pos['entry'],
                    'exit': exit_price,
                    'sl': pos['sl'],
                    'tp': pos['tp'],
                    'profit': round(profit, 2),
                    'lot': pos['lot'],
                    'duration_hours': (timestamp - pos['open_time']).total_seconds() / 3600,
                    'outcome': outcome,
                    'timestamp': timestamp.isoformat()
                }
                self.trades.append(trade)
                closed.append(pos)

                if pos['pair'] not in self.trade_markers:
                    self.trade_markers[pos['pair']] = []
                self.trade_markers[pos['pair']].append({
                    'time': timestamp,
                    'price': pos['entry'],
                    'type': pos['type']
                })

        for pos in closed:
            self.open_positions.remove(pos)

    def update_equity(self, prices):
        equity = self.balance
        for pos in self.open_positions:
            pair = pos['pair']
            if pair in prices:
                close = prices[pair]
                pip_sz = self.pip_size(pair)
                pips = (close - pos['entry']) / pip_sz
                if pos['type'] == 'SELL':
                    pips = -pips
                equity += pips * 10.0 * pos['lot']
        self.equity = equity
        self.equity_history.append(equity)

    def run(self, data_dict, tf='H1'):
        # Align data
        aligned_data = {}
        all_ts = set()
        for pair, df in data_dict.items():
            if len(df) < 50:
                continue
            df = df.copy()
            if df.index.tz is None:
                df.index = df.index.tz_localize('UTC')
            else:
                df.index = df.index.tz_convert('UTC')
            df = df.sort_index()
            aligned_data[pair] = df
            all_ts.update(df.index)

        if not aligned_data:
            log("❌ Нет данных", 1, 'red')
            return

        all_ts = sorted(all_ts)
        log(f"✅ Backtest: {len(aligned_data)} пар, {len(all_ts)} баров", 1, 'green')

        for ts in all_ts:
            current = {}
            for pair, df in aligned_data.items():
                if ts in df.index:
                    row = df.loc[ts]
                    current[pair] = {'high': row['high'], 'low': row['low'], 'close': row['close']}

            if not current:
                continue

            closes = {p: v['close'] for p, v in current.items()}
            self.update_equity(closes)

            # Check exits
            for pair in aligned_data:
                if pair in current:
                    self.check_positions(
                        current[pair]['high'],
                        current[pair]['low'],
                        current[pair]['close'],
                        ts
                    )

            # Generate signals (on closed bar) - ИСПОЛЬЗУЕМ СТРАТЕГИЮ
            for pair, df in aligned_data.items():
                df_slice = df[df.index <= ts]
                if len(df_slice) < 30:
                    continue

                decision, details = self.strategy.generate_signal(df_slice, pair, tf=tf)
                if decision:
                    lot = self.calculate_lot(pair, details['sl'], details['price'])
                    pos = {
                        'pair': pair,
                        'type': decision,
                        'entry': details['price'],
                        'sl': details['sl'],
                        'tp': details['tp'],
                        'lot': lot,
                        'open_time': ts
                    }
                    self.open_positions.append(pos)
                    if self.debug:
                        log(f"✅ {decision} {pair} @ {details['price']:.5f} | SL={details['sl']:.5f} TP={details['tp']:.5f}", 1, 'green')

    def summary(self):
        if not self.trades:
            return {"error": "No trades"}

        wins = [t for t in self.trades if t['profit'] > 0]
        losses = [t for t in self.trades if t['profit'] <= 0]
        total = sum(t['profit'] for t in self.trades)

        peak = self.equity_history[0]
        max_dd = 0.0
        for eq in self.equity_history:
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak * 100 if peak != 0 else 0
            max_dd = max(max_dd, dd)

        pf_num = abs(sum(t['profit'] for t in wins))
        pf_den = abs(sum(t['profit'] for t in losses))
        profit_factor = round(pf_num / pf_den, 2) if losses and pf_den != 0 else float('inf')

        avg_gain = np.mean([t['profit'] for t in wins]) if wins else 0
        avg_loss = np.mean([t['profit'] for t in losses]) if losses else 0

        # --- ИСПОЛЬЗУЕМ ПАРАМЕТРЫ ИЗ СТРАТЕГИИ, ЕСЛИ НУЖНО ---
        # Например, SL и TP могут быть фиксированы или из стратегии.
        # Пока используем из config, как в старом коде.
        from config import SL_PIPS, TP_PIPS

        return {
            'initial_balance': round(INITIAL_BALANCE, 2),
            'final_balance': round(self.balance, 2),
            'total_profit': round(total, 2),
            'profit_percent': round(total / INITIAL_BALANCE * 100, 2),
            'max_drawdown_percent': round(max_dd, 2),
            'total_trades': len(self.trades),
            'win_rate': round(len(wins) / len(self.trades) * 100, 1) if self.trades else 0,
            'profit_factor': profit_factor,
            'avg_gain': round(avg_gain, 2),
            'avg_loss': round(avg_loss, 2),
            'sl_pips': SL_PIPS,
            'tp_pips': TP_PIPS,
            'strategy_name': self.strategy.name() # Добавим имя стратегии в отчёт
        }

    def save_report(self, filename='report.json'):
        try:
            report = {
                'summary': self.summary(),
                'trades': self.trades,
                'equity_history': [round(x, 2) for x in self.equity_history]
            }
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            log(f"💾 Отчёт: {filename}", 1, 'cyan')
        except Exception as e:
            log(f"❌ Ошибка: {e}", 1, 'red')

    def plot_equity_curve(self, filename='equity.png'):
        try:
            plt.figure(figsize=(10, 4))
            plt.plot(self.equity_history, color='darkgreen', linewidth=1.5)
            plt.axhline(INITIAL_BALANCE, color='gray', linestyle='--', alpha=0.6)
            summary_data = self.summary()
            plt.title(f'{summary_data.get("strategy_name", "Strategy")} | {summary_data.get("total_trades", 0)} trades', fontsize=12)
            plt.ylabel('Balance, $')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(filename, dpi=150)
            plt.close()
            log(f"📈 Equity: {filename}", 1, 'green')
        except Exception as e:
            log(f"⚠️ Equity plot fail: {e}", 1, 'yellow')

# Для совместимости, можно переименовать класс
HunterBacktester = Backtester