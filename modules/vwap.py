"""
Volume Weighted Average Price (VWAP) Helper Module

This module provides a custom VWAP implementation for intraday trading strategies.
The VWAP is calculated as the cumulative sum of (price × volume) divided by the
cumulative sum of volume over a specified time period.

Classes:
    IntraVWAP: Rolling intraday VWAP calculator that resets daily
"""

from AlgorithmImports import *


class IntraVWAP:
    """
    Intraday Volume Weighted Average Price calculator.

    This class calculates the VWAP from market open, resetting each trading day.
    It maintains running totals of price-volume products and volumes to compute
    the volume-weighted average price.
    """

    def __init__(self, algorithm, symbol):
        """
        Initialize the IntraVWAP calculator.

        Args:
            algorithm: QCAlgorithm instance for time access
            symbol: The symbol to calculate VWAP for
        """
        self.algorithm = algorithm
        self.symbol = symbol
        self.cumulative_pv = 0.0  # Cumulative price × volume
        self.cumulative_volume = 0.0  # Cumulative volume
        self.current_date = None
        self.vwap_value = 0.0
        self.is_ready = False

    @property
    def Current(self):
        """Get the current VWAP value."""
        return SimpleIndicatorValue(self.vwap_value)

    @property
    def IsReady(self):
        """Check if the VWAP has sufficient data to be valid."""
        return self.is_ready and self.cumulative_volume > 0

    def Update(self, bar):
        """
        Update the VWAP calculation with a new price bar.

        Args:
            bar: TradeBar with Time, Close, and Volume data
        """
        # Get the current trading date
        bar_date = bar.Time.date()

        # Reset if new trading day
        if self.current_date is None or bar_date != self.current_date:
            self.Reset(bar_date)

        # Calculate typical price (using Close for simplicity, could use HLC/3)
        typical_price = bar.Close
        volume = bar.Volume

        # Guard against zero or negative volume
        if volume <= 0:
            return

        # Update cumulative values
        self.cumulative_pv += typical_price * volume
        self.cumulative_volume += volume

        # Calculate VWAP
        if self.cumulative_volume > 0:
            self.vwap_value = self.cumulative_pv / self.cumulative_volume
            self.is_ready = True

    def Reset(self, date=None):
        """
        Reset the VWAP calculation for a new trading period.

        Args:
            date: Optional date to set as current date
        """
        self.cumulative_pv = 0.0
        self.cumulative_volume = 0.0
        self.vwap_value = 0.0
        self.is_ready = False
        if date:
            self.current_date = date

    def GetVWAP(self):
        """
        Get the current VWAP value.

        Returns:
            float: Current VWAP value, or 0.0 if not ready
        """
        return self.vwap_value if self.IsReady else 0.0


class SimpleIndicatorValue:
    """Simple wrapper to match QuantConnect indicator value interface."""

    def __init__(self, value):
        self.Value = value
        self.Time = datetime.now()


class VWAPBands:
    """
    VWAP with standard deviation bands.

    Extends the basic VWAP calculation to include upper and lower bands
    based on standard deviation of prices from VWAP.
    """

    def __init__(self, algorithm, symbol, period=20, std_dev_multiplier=2.0):
        """
        Initialize VWAP with bands.

        Args:
            algorithm: QCAlgorithm instance
            symbol: Trading symbol
            period: Number of bars for standard deviation calculation
            std_dev_multiplier: Multiplier for standard deviation bands
        """
        self.vwap = IntraVWAP(algorithm, symbol)
        self.period = period
        self.std_dev_multiplier = std_dev_multiplier
        self.price_deviations = []
        self.upper_band = 0.0
        self.lower_band = 0.0

    @property
    def Current(self):
        """Get current VWAP value."""
        return self.vwap.Current

    @property
    def IsReady(self):
        """Check if VWAP and bands are ready."""
        return self.vwap.IsReady and len(self.price_deviations) >= self.period

    @property
    def UpperBand(self):
        """Get upper band value."""
        return self.upper_band

    @property
    def LowerBand(self):
        """Get lower band value."""
        return self.lower_band

    def Update(self, bar):
        """
        Update VWAP and bands with new bar data.

        Args:
            bar: TradeBar with price and volume data
        """
        # Update base VWAP
        self.vwap.Update(bar)

        if self.vwap.IsReady:
            # Calculate price deviation from VWAP
            deviation = bar.Close - self.vwap.GetVWAP()
            self.price_deviations.append(deviation)

            # Maintain rolling window of deviations
            if len(self.price_deviations) > self.period:
                self.price_deviations.pop(0)

            # Calculate standard deviation and bands
            if len(self.price_deviations) >= self.period:
                mean_deviation = sum(self.price_deviations) / len(self.price_deviations)
                variance = sum((d - mean_deviation) ** 2 for d in self.price_deviations) / len(self.price_deviations)
                std_dev = variance ** 0.5

                self.upper_band = self.vwap.GetVWAP() + (self.std_dev_multiplier * std_dev)
                self.lower_band = self.vwap.GetVWAP() - (self.std_dev_multiplier * std_dev)

    def Reset(self, date=None):
        """Reset VWAP and bands."""
        self.vwap.Reset(date)
        self.price_deviations = []
        self.upper_band = 0.0
        self.lower_band = 0.0

    def GetVWAP(self):
        """Get current VWAP value."""
        return self.vwap.GetVWAP()


def CreateVWAPIndicator(algorithm, symbol, use_bands=False, **kwargs):
    """
    Factory function to create VWAP indicators.

    Args:
        algorithm: QCAlgorithm instance
        symbol: Trading symbol
        use_bands: Whether to create VWAP with bands
        **kwargs: Additional arguments for VWAPBands

    Returns:
        IntraVWAP or VWAPBands instance
    """
    if use_bands:
        return VWAPBands(algorithm, symbol, **kwargs)
    else:
        return IntraVWAP(algorithm, symbol)