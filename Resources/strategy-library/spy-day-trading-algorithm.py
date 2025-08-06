# QUANTCONNECT.COM - Democratizing Finance, Empowering Individuals.
# Lean Algorithmic Trading Engine v2.0. Copyright 2014 QuantConnect Corporation.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from AlgorithmImports import *

class SPYIntradayMeanReversionDayTrading(QCAlgorithm):
    """
    SPY Intraday Mean Reversion Day Trading Strategy
    
    This algorithm combines momentum and mean reversion techniques to day trade the SPY ETF.
    It uses RSI, Bollinger Bands, and volume analysis to identify entry and exit points
    while maintaining strict risk management through stop losses and position sizing.
    
    Entry Conditions:
    - Long: RSI < 30, price at lower Bollinger Band, high volume
    - Short: RSI > 70, price at upper Bollinger Band, high volume
    
    Exit Conditions:
    - Profit targets: price reaches middle Bollinger Band or RSI normalizes
    - Stop loss: 0.5% adverse move
    - Time-based: all positions closed 30 minutes before market close
    
    Risk Management:
    - Maximum 10% of portfolio per trade
    - Maximum 2% daily loss limit
    - Maximum 5 trades per day
    - Only one position at a time
    """
    
    def Initialize(self):
        """Initialize the algorithm"""
        # Set algorithm parameters
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)
        
        # Add SPY equity with minute resolution for day trading
        self.spy = self.AddEquity("SPY", Resolution.Minute)
        self.spy.SetDataNormalizationMode(DataNormalizationMode.Raw)
        
        # Create technical indicators
        self.rsi = self.RSI("SPY", 14, Resolution.Minute)
        self.bollinger_bands = self.BB("SPY", 20, 2, Resolution.Minute)
        self.volume_sma = self.SMA("SPY", 20, Resolution.Daily, Field.Volume)
        self.price_sma = self.SMA("SPY", 20, Resolution.Minute)
        
        # Risk management parameters
        self.daily_loss_limit = 0.02  # 2% daily loss limit
        self.position_size_limit = 0.10  # 10% max position size
        self.stop_loss_percentage = 0.005  # 0.5% stop loss
        self.max_trades_per_day = 5
        
        # Trading state variables
        self.trade_count_today = 0
        self.current_day = None
        self.entry_price = 0
        self.is_long = False
        self.is_short = False
        self.daily_start_cash = self.Portfolio.Cash
        
        # Schedule daily reset
        self.Schedule.On(
            self.DateRules.EveryDay("SPY"),
            self.TimeRules.BeforeMarketClose("SPY", 30),
            self.EndOfDayCleanup
        )
        
        # Schedule position cleanup before market close
        self.Schedule.On(
            self.DateRules.EveryDay("SPY"),
            self.TimeRules.BeforeMarketClose("SPY", 30),
            self.CloseAllPositions
        )
        
    def OnData(self, data):
        """Main trading logic executed on each data point"""
        # Ensure we have all required data
        if not self.IsDataReady() or not data.ContainsKey("SPY"):
            return
            
        # Reset daily counters if new day
        if self.current_day != self.Time.date():
            self.ResetDailyCounters()
            
        # Check if we should trade (trading hours and daily limits)
        if not self.ShouldTrade():
            return
            
        current_price = data["SPY"].Price
        
        # Check for exit conditions first
        if self.Portfolio.Invested:
            self.CheckExitConditions(current_price)
        
        # Check for entry conditions if not invested
        if not self.Portfolio.Invested and self.trade_count_today < self.max_trades_per_day:
            self.CheckEntryConditions(current_price, data["SPY"].Volume)
            
    def IsDataReady(self):
        """Check if all indicators have sufficient data"""
        return (self.rsi.IsReady and 
                self.bollinger_bands.IsReady and 
                self.volume_sma.IsReady and
                self.price_sma.IsReady)
    
    def ShouldTrade(self):
        """Determine if we should execute trades based on time and risk limits"""
        # Check if market is open and within trading hours (9:30 AM to 3:00 PM EST)
        if not self.IsMarketOpen("SPY"):
            return False
            
        # Check if we're within trading hours
        market_time = self.Time.astimezone(self.TimeZone)
        if market_time.hour < 9 or (market_time.hour == 9 and market_time.minute < 30):
            return False
        if market_time.hour >= 15:  # Stop trading at 3:00 PM
            return False
            
        # Check daily loss limit
        current_portfolio_value = self.Portfolio.TotalPortfolioValue
        daily_pnl = (current_portfolio_value - self.daily_start_cash) / self.daily_start_cash
        if daily_pnl <= -self.daily_loss_limit:
            self.Debug(f"Daily loss limit reached: {daily_pnl:.2%}")
            return False
            
        return True
    
    def CheckEntryConditions(self, price, volume):
        """Check for long and short entry conditions"""
        rsi_value = self.rsi.Current.Value
        bb_upper = self.bollinger_bands.UpperBand.Current.Value
        bb_lower = self.bollinger_bands.LowerBand.Current.Value
        volume_avg = self.volume_sma.Current.Value
        
        # Volume confirmation (current volume should be above average)
        volume_confirmation = volume > volume_avg
        
        # Long entry conditions
        if (rsi_value < 30 and 
            price <= bb_lower * 1.002 and  # Allow small tolerance
            volume_confirmation and
            not self.Portfolio.Invested):
            
            self.EnterLongPosition(price)
            
        # Short entry conditions  
        elif (rsi_value > 70 and 
              price >= bb_upper * 0.998 and  # Allow small tolerance
              volume_confirmation and
              not self.Portfolio.Invested):
            
            self.EnterShortPosition(price)
    
    def CheckExitConditions(self, price):
        """Check for exit conditions on existing positions"""
        rsi_value = self.rsi.Current.Value
        bb_middle = self.bollinger_bands.MiddleBand.Current.Value
        
        # Calculate current P&L percentage
        if self.is_long:
            pnl_pct = (price - self.entry_price) / self.entry_price
        elif self.is_short:
            pnl_pct = (self.entry_price - price) / self.entry_price
        else:
            return
        
        # Stop loss condition
        if pnl_pct <= -self.stop_loss_percentage:
            self.ExitPosition("Stop Loss")
            return
        
        # Profit target conditions
        if self.is_long:
            # Exit long position
            if price >= bb_middle or rsi_value > 50:
                self.ExitPosition("Profit Target - Long")
                
        elif self.is_short:
            # Exit short position  
            if price <= bb_middle or rsi_value < 50:
                self.ExitPosition("Profit Target - Short")
    
    def EnterLongPosition(self, price):
        """Enter a long position"""
        position_size = self.CalculatePositionSize(price)
        if position_size > 0:
            self.MarketOrder("SPY", position_size)
            self.entry_price = price
            self.is_long = True
            self.is_short = False
            self.trade_count_today += 1
            self.Debug(f"Entered LONG position at ${price:.2f}, Size: {position_size}")
    
    def EnterShortPosition(self, price):
        """Enter a short position"""
        position_size = self.CalculatePositionSize(price)
        if position_size > 0:
            self.MarketOrder("SPY", -position_size)
            self.entry_price = price
            self.is_long = False
            self.is_short = True
            self.trade_count_today += 1
            self.Debug(f"Entered SHORT position at ${price:.2f}, Size: {position_size}")
    
    def ExitPosition(self, reason):
        """Exit current position"""
        if self.Portfolio.Invested:
            self.Liquidate("SPY")
            self.Debug(f"Exited position - Reason: {reason}")
            
        self.is_long = False
        self.is_short = False
        self.entry_price = 0
    
    def CalculatePositionSize(self, price):
        """Calculate position size based on risk management rules"""
        # Calculate maximum position size based on portfolio percentage
        max_position_value = self.Portfolio.TotalPortfolioValue * self.position_size_limit
        max_shares = int(max_position_value / price)
        
        # Ensure we don't exceed available buying power
        available_cash = self.Portfolio.Cash
        max_affordable_shares = int(available_cash / price)
        
        return min(max_shares, max_affordable_shares)
    
    def CloseAllPositions(self):
        """Close all positions before market close"""
        if self.Portfolio.Invested:
            self.Liquidate("SPY")
            self.Debug("Closed all positions before market close")
            self.is_long = False
            self.is_short = False
            self.entry_price = 0
    
    def ResetDailyCounters(self):
        """Reset daily tracking variables"""
        self.current_day = self.Time.date()
        self.trade_count_today = 0
        self.daily_start_cash = self.Portfolio.TotalPortfolioValue
        self.Debug(f"New trading day: {self.current_day}")
    
    def EndOfDayCleanup(self):
        """End of day cleanup and reporting"""
        daily_pnl = (self.Portfolio.TotalPortfolioValue - self.daily_start_cash) / self.daily_start_cash
        self.Debug(f"End of day - Trades: {self.trade_count_today}, P&L: {daily_pnl:.2%}")
    
    def OnOrderEvent(self, orderEvent):
        """Handle order events"""
        if orderEvent.Status == OrderStatus.Filled:
            self.Debug(f"Order filled: {orderEvent}")