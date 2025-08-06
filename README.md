![QuantConnect Logo](https://cdn.quantconnect.com/web/i/logo-small.png)
# QuantConnect Documentation

[Documentation][1] | [LEAN API][2] | [Download LEAN][3] | [Discord Channel][4]
----------

This repository is the primary source for documentation for QuantConnect.com. If you have edits to the documentation, please submit a pull request for the fix.

Contributors of accepted pull requests will receive a 2 month free Prime subscription on QuantConnect. Once your pull request has been merged, write to us at [support@quantconnect.com][5] with a link to your PR to claim your free live trading! =) QuantConnect <3 open source.

Lean Engine is an open source fully-managed C# algorithmic trading engine built for desktop and cloud usage. It was designed in Mono and operates on Windows, Linux, and Mac platforms. For more information about the LEAN Algorithmic Trading engine, see the [Lean Engine Repository][6].

## SPY MACD Intraday Strategy ##

This repository includes a complete example implementation of an intraday SPY MACD trading strategy with VWAP filtering and risk management.

### Quick Start

1. **Main Algorithm**: `algos/spy_macd_intraday.py`
   - Production-ready QCAlgorithm implementation
   - 5-minute bar resolution with MACD (6,13,4) and VWAP indicators
   - Intraday trading windows: 9:35-11:30 AM & 1:30-3:30 PM ET
   - Risk management: 0.1% per trade, 1% daily loss limit

2. **VWAP Module**: `modules/vwap.py`
   - Custom intraday VWAP implementation
   - Includes VWAP bands with standard deviation
   - Daily reset functionality for intraday calculations

3. **Tests**: `tests/test_vwap.py`
   - Comprehensive pytest test suite for VWAP calculations
   - Validates accuracy and edge cases

### Usage

**Local Backtesting with LEAN CLI:**
```bash
lean backtest "SPY-MACD" --algorithm-file algos/spy_macd_intraday.py
```

**Running Tests:**
```bash
pytest tests/test_vwap.py -v
```

**Algorithm Parameters:**
- `fast_period`: MACD fast EMA (default: 6)
- `slow_period`: MACD slow EMA (default: 13) 
- `signal_period`: MACD signal EMA (default: 4)
- `risk_per_trade`: Risk per trade (default: 0.1%)
- `max_daily_loss`: Daily loss limit (default: 1%)

### Strategy Details

**Entry Conditions:**
- Long: MACD crosses above signal below zero AND price > VWAP
- Short: MACD crosses below signal above zero AND price < VWAP

**Exit Conditions:**
- Stop loss: 1x ATR from entry
- Take profit: 2x ATR from entry
- Opposite signal trigger
- 10 minutes before market close

**Risk Management:**
- Position sizing based on ATR stop distance
- Maximum 1% daily portfolio loss
- Trading pause after 3 consecutive losses

## New Documentation Requests and Edits ##

Please submit new documentation requests as an issue to the [Documentation repository][7]. Before submitting an issue, please read others to ensure it is not a duplicate. Edits and fixes for clarity are warmly welcomed!

## Contributors and Pull Requests ##

Contributions are very warmly welcomed, but we ask you read the existing code to see how it is formatted and commented, and to ensure contributions match the existing style. All code submissions must include accompanying tests. Please see the [contributor guidelines][8].

[1]: https://www.quantconnect.com/docs
[2]: https://www.quantconnect.com/docs/v2/lean-cli/api-reference
[3]: https://github.com/QuantConnect/Lean/archive/master.zip
[4]: https://www.quantconnect.com/slack
[5]: mailto:support@quantconnect.com
[6]: https://github.com/QuantConnect/Lean
[7]: https://github.com/QuantConnect/Documentation/issues
[8]: https://github.com/QuantConnect/Lean/blob/master/CONTRIBUTING.md
