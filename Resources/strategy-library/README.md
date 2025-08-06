# SPY Day Trading Strategy Documentation

This directory contains documentation and implementation for a comprehensive SPY day trading strategy designed for the QuantConnect platform.

## Files

### 1. spy-intraday-mean-reversion-day-trading.html
- **Purpose**: Complete strategy documentation with detailed explanation
- **Content**: Strategy overview, entry/exit conditions, risk management, technical indicators, implementation notes
- **Target Audience**: Traders and developers wanting to understand the strategy methodology

### 2. spy-day-trading-algorithm.py
- **Purpose**: Full Python implementation of the strategy for QuantConnect
- **Content**: Complete algorithm code with technical indicators, risk management, and position management
- **Features**:
  - RSI and Bollinger Bands for entry signals
  - Volume confirmation
  - Strict risk management (stop losses, position sizing, daily limits)
  - Automated position cleanup before market close
  - Comprehensive logging and debugging

## Strategy Overview

The SPY Intraday Mean Reversion Day Trading strategy combines momentum and mean reversion techniques to capture short-term price movements in the SPY ETF. 

### Key Features:
- **Asset**: SPY (S&P 500 ETF)
- **Timeframe**: Intraday (minute-level data)
- **Style**: Day trading with mean reversion bias
- **Risk Management**: Comprehensive with multiple safeguards

### Entry Conditions:
- **Long**: RSI < 30, price at lower Bollinger Band, high volume
- **Short**: RSI > 70, price at upper Bollinger Band, high volume

### Exit Conditions:
- Profit targets based on mean reversion to Bollinger Band middle
- 0.5% stop losses
- Time-based exits before market close

### Risk Management:
- Maximum 10% position size per trade
- Maximum 2% daily loss limit
- Maximum 5 trades per day
- Single position at a time

## Usage

### For Documentation:
1. Review the HTML file for complete strategy explanation
2. Use as educational material for understanding day trading concepts
3. Reference for implementing similar strategies

### For Implementation:
1. Copy the Python algorithm to QuantConnect platform
2. Backtest with appropriate date ranges
3. Validate performance metrics
4. Consider paper trading before live deployment

## Implementation Notes

- Strategy is designed for US market hours (9:30 AM - 3:00 PM EST)
- Requires minute-level data for optimal execution
- Consider transaction costs and slippage in live trading
- Validate performance across different market conditions

## Risk Disclaimers

- Day trading involves substantial risk
- Past performance does not guarantee future results
- Strategy is for educational purposes only
- Always test thoroughly before deploying with real capital

## Contributing

When modifying this strategy:
1. Update both HTML documentation and Python implementation
2. Validate syntax and logic
3. Test with backtesting before committing changes
4. Update this README if adding new files or features