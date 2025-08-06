"""
SPY MACD Intraday Trading Strategy

This algorithm implements an intraday SPY MACD strategy with the following specifications:
- Resolution: 5-minute bars (consolidate minute data)
- Indicators: MACD (6,13,4 EMA) + intraday VWAP filter
- Trade times: 9:35-11:30 AM & 1:30-3:30 PM ET
- Entry: Long when MACD line crosses above signal below zero AND price > VWAP
         Short when MACD line crosses below signal above zero AND price < VWAP
- Position sizing: Risk 0.1% equity per trade using 1 × 5-min ATR stop
- Exit: 2 × ATR target, stop-loss, opposite signal, or 10 min before market close
- Risk management: Max 1% daily loss; pause after 3 consecutive losers

Parameters:
- fast_period: MACD fast EMA period (default: 6)
- slow_period: MACD slow EMA period (default: 13)
- signal_period: MACD signal line EMA period (default: 4)
- risk_per_trade: Risk percentage per trade (default: 0.001 = 0.1%)
- max_daily_loss: Maximum daily loss percentage (default: 0.01 = 1%)
- atr_period: ATR period for stop/target calculation (default: 14)
"""

from AlgorithmImports import *


class SpyMacdIntradayAlgorithm(QCAlgorithm):
    """Intraday SPY MACD strategy with VWAP filter and risk management."""

    def Initialize(self):
        """Initialize algorithm parameters and indicators."""
        # Set backtest parameters
        self.SetStartDate(2018, 1, 1)
        self.SetEndDate(2025, 7, 31)
        self.SetCash(100_000)
        self.SetBrokerageModel(BrokerageName.InteractiveBrokersBrokerage)

        # Algorithm parameters
        self.fast_period = 6
        self.slow_period = 13
        self.signal_period = 4
        self.risk_per_trade = 0.001  # 0.1%
        self.max_daily_loss = 0.01   # 1%
        self.atr_period = 14

        # Add SPY
        self.spy = self.AddEquity("SPY", Resolution.Minute).Symbol

        # Create 5-minute consolidator
        self.five_minute_bars = {}
        consolidator = TradeBarConsolidator(timedelta(minutes=5))
        consolidator.DataConsolidated += self.OnFiveMinuteData
        self.SubscriptionManager.AddConsolidator(self.spy, consolidator)

        # Initialize indicators
        self.macd = MovingAverageConvergenceDivergence(self.fast_period, self.slow_period, self.signal_period)
        self.atr = AverageTrueRange(self.atr_period)
        self.vwap = None  # Will be reset daily

        # Trading state variables
        self.last_trade_time = None
        self.consecutive_losses = 0
        self.daily_pnl = 0
        self.start_of_day_portfolio_value = self.Portfolio.TotalPortfolioValue
        self.current_position = 0  # 1 for long, -1 for short, 0 for flat
        self.entry_price = 0
        self.stop_loss_price = 0
        self.take_profit_price = 0

        # Trading hours
        self.morning_start = time(9, 35)
        self.morning_end = time(11, 30)
        self.afternoon_start = time(13, 30)
        self.afternoon_end = time(15, 30)
        self.market_close_buffer = time(15, 50)  # 10 min before close

        # Warmup indicators
        self.SetWarmUp(timedelta(days=30))

        # Risk management
        self.SetRiskManagement(MaximumDrawdownPercentPerSecurity(0.1))

    def OnFiveMinuteData(self, sender, consolidated_bar):
        """Process 5-minute consolidated data."""
        if self.IsWarmingUp:
            return

        # Store 5-minute bar
        self.five_minute_bars[consolidated_bar.EndTime] = consolidated_bar

        # Update indicators
        self.macd.Update(consolidated_bar.EndTime, consolidated_bar.Close)
        self.atr.Update(consolidated_bar)

        # Update VWAP (reset daily)
        current_date = consolidated_bar.EndTime.date()
        if self.vwap is None or self.vwap.EndTime.date() != current_date:
            self.vwap = self.VWAP(self.spy, 1440)  # Daily VWAP

        # Check for trading signals
        self.CheckTradingSignals(consolidated_bar)

    def CheckTradingSignals(self, bar):
        """Check for entry and exit signals."""
        current_time = bar.EndTime.time()

        # Check if we're in trading hours
        if not self.IsInTradingHours(current_time):
            return

        # Check daily loss limit
        if self.daily_pnl <= -self.max_daily_loss * self.start_of_day_portfolio_value:
            self.Debug(f"Daily loss limit reached: {self.daily_pnl}")
            return

        # Check consecutive losses
        if self.consecutive_losses >= 3:
            self.Debug(f"Paused due to {self.consecutive_losses} consecutive losses")
            return

        # Check if indicators are ready
        if not (self.macd.IsReady and self.atr.IsReady and self.vwap.IsReady):
            return

        # Get current values
        macd_value = self.macd.Current.Value
        signal_value = self.macd.Signal.Current.Value
        current_price = bar.Close
        vwap_value = self.vwap.Current.Value
        atr_value = self.atr.Current.Value

        # Check for exit signals first
        self.CheckExitSignals(bar, current_price, atr_value)

        # Only check entry if not currently in a position
        if self.current_position == 0:
            self.CheckEntrySignals(bar, macd_value, signal_value, current_price, vwap_value, atr_value)

    def CheckEntrySignals(self, bar, macd_value, signal_value, current_price, vwap_value, atr_value):
        """Check for entry signals."""
        # Get previous MACD values for crossover detection
        if len(self.five_minute_bars) < 2:
            return

        prev_bars = list(self.five_minute_bars.values())[-2:]
        if len(prev_bars) < 2:
            return

        # Calculate position size based on ATR stop
        if atr_value == 0:
            return

        stop_distance = atr_value
        position_value = self.risk_per_trade * self.Portfolio.TotalPortfolioValue / stop_distance
        quantity = int(position_value / current_price)

        if quantity == 0:
            return

        # Long signal: MACD crosses above signal below zero AND price > VWAP
        if (macd_value > signal_value and
            macd_value < 0 and
            current_price > vwap_value):

            # Check for crossover
            if hasattr(self, 'prev_macd') and hasattr(self, 'prev_signal'):
                if self.prev_macd <= self.prev_signal:  # Previous bar was below
                    self.EnterLongPosition(quantity, current_price, atr_value)

        # Short signal: MACD crosses below signal above zero AND price < VWAP
        elif (macd_value < signal_value and
              macd_value > 0 and
              current_price < vwap_value):

            # Check for crossover
            if hasattr(self, 'prev_macd') and hasattr(self, 'prev_signal'):
                if self.prev_macd >= self.prev_signal:  # Previous bar was above
                    self.EnterShortPosition(quantity, current_price, atr_value)

        # Store current values for next iteration
        self.prev_macd = macd_value
        self.prev_signal = signal_value

    def EnterLongPosition(self, quantity, entry_price, atr_value):
        """Enter a long position with stop loss and take profit."""
        self.MarketOrder(self.spy, quantity)
        self.current_position = 1
        self.entry_price = entry_price
        self.stop_loss_price = entry_price - atr_value
        self.take_profit_price = entry_price + (2 * atr_value)

        self.Debug(f"Entered LONG: {quantity} shares at {entry_price:.2f}, "
                  f"Stop: {self.stop_loss_price:.2f}, Target: {self.take_profit_price:.2f}")

    def EnterShortPosition(self, quantity, entry_price, atr_value):
        """Enter a short position with stop loss and take profit."""
        self.MarketOrder(self.spy, -quantity)
        self.current_position = -1
        self.entry_price = entry_price
        self.stop_loss_price = entry_price + atr_value
        self.take_profit_price = entry_price - (2 * atr_value)

        self.Debug(f"Entered SHORT: {quantity} shares at {entry_price:.2f}, "
                  f"Stop: {self.stop_loss_price:.2f}, Target: {self.take_profit_price:.2f}")

    def CheckExitSignals(self, bar, current_price, atr_value):
        """Check for exit signals."""
        if self.current_position == 0:
            return

        current_time = bar.EndTime.time()
        should_exit = False
        exit_reason = ""

        # Check time-based exit (10 min before market close)
        if current_time >= self.market_close_buffer:
            should_exit = True
            exit_reason = "Market close approaching"

        # Check stop loss and take profit
        elif self.current_position == 1:  # Long position
            if current_price <= self.stop_loss_price:
                should_exit = True
                exit_reason = "Stop loss hit"
            elif current_price >= self.take_profit_price:
                should_exit = True
                exit_reason = "Take profit hit"

        elif self.current_position == -1:  # Short position
            if current_price >= self.stop_loss_price:
                should_exit = True
                exit_reason = "Stop loss hit"
            elif current_price <= self.take_profit_price:
                should_exit = True
                exit_reason = "Take profit hit"

        # Check for opposite signal
        if not should_exit:
            macd_value = self.macd.Current.Value
            signal_value = self.macd.Signal.Current.Value
            vwap_value = self.vwap.Current.Value

            if self.current_position == 1:  # Long position
                if (macd_value < signal_value and
                    macd_value > 0 and
                    current_price < vwap_value):
                    should_exit = True
                    exit_reason = "Opposite signal"

            elif self.current_position == -1:  # Short position
                if (macd_value > signal_value and
                    macd_value < 0 and
                    current_price > vwap_value):
                    should_exit = True
                    exit_reason = "Opposite signal"

        if should_exit:
            self.ExitPosition(exit_reason)

    def ExitPosition(self, reason):
        """Exit current position and update tracking variables."""
        if self.current_position == 0:
            return

        self.Liquidate(self.spy)

        # Calculate P&L for this trade
        position_pnl = 0
        holdings = self.Portfolio[self.spy]
        if holdings.Quantity != 0:
            if self.current_position == 1:  # Was long
                position_pnl = (holdings.Price - self.entry_price) * abs(holdings.Quantity)
            else:  # Was short
                position_pnl = (self.entry_price - holdings.Price) * abs(holdings.Quantity)

        # Update consecutive losses
        if position_pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0

        self.daily_pnl += position_pnl

        self.Debug(f"Exited position - Reason: {reason}, P&L: ${position_pnl:.2f}, "
                  f"Consecutive losses: {self.consecutive_losses}")

        # Reset position tracking
        self.current_position = 0
        self.entry_price = 0
        self.stop_loss_price = 0
        self.take_profit_price = 0

    def IsInTradingHours(self, current_time):
        """Check if current time is within defined trading hours."""
        return ((self.morning_start <= current_time <= self.morning_end) or
                (self.afternoon_start <= current_time <= self.afternoon_end))

    def OnEndOfDay(self, symbol):
        """Reset daily tracking variables."""
        if symbol == self.spy:
            self.daily_pnl = 0
            self.start_of_day_portfolio_value = self.Portfolio.TotalPortfolioValue

            # Exit any open positions at end of day
            if self.current_position != 0:
                self.ExitPosition("End of day")

    def OnData(self, data):
        """Main data handler - processing is done in OnFiveMinuteData."""
        pass