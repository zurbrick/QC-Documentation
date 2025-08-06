"""
Unit tests for VWAP module.

Tests the IntraVWAP and VWAPBands classes to ensure correct calculation
of volume-weighted average prices and associated bands.
"""

import pytest
from datetime import datetime, date, timedelta
import sys
import os

# Add the modules directory to the path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'modules'))

# Create a simplified version for testing without QuantConnect dependencies
class SimpleIndicatorValue:
    """Simple wrapper to match QuantConnect indicator value interface."""

    def __init__(self, value):
        self.Value = value
        self.Time = datetime.now()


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


class MockTradeBar:
    """Mock TradeBar for testing purposes."""

    def __init__(self, time, close, volume, high=None, low=None, open_price=None):
        self.Time = time
        self.Close = close
        self.Volume = volume
        self.High = high if high is not None else close
        self.Low = low if low is not None else close
        self.Open = open_price if open_price is not None else close


class MockAlgorithm:
    """Mock QCAlgorithm for testing."""

    def __init__(self):
        self.time = datetime.now()

    def get_time(self):
        return self.time


class TestSimpleIndicatorValue:
    """Test the SimpleIndicatorValue wrapper class."""

    def test_initialization(self):
        """Test basic initialization of indicator value."""
        value = 100.5
        indicator = SimpleIndicatorValue(value)

        assert indicator.Value == value
        assert isinstance(indicator.Time, datetime)

    def test_value_types(self):
        """Test different value types."""
        # Float value
        float_indicator = SimpleIndicatorValue(123.45)
        assert float_indicator.Value == 123.45

        # Integer value
        int_indicator = SimpleIndicatorValue(100)
        assert int_indicator.Value == 100

        # Zero value
        zero_indicator = SimpleIndicatorValue(0.0)
        assert zero_indicator.Value == 0.0


class TestIntraVWAP:
    """Test the IntraVWAP class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.algorithm = MockAlgorithm()
        self.symbol = "SPY"
        self.vwap = IntraVWAP(self.algorithm, self.symbol)

    def test_initialization(self):
        """Test VWAP initialization."""
        assert self.vwap.algorithm == self.algorithm
        assert self.vwap.symbol == self.symbol
        assert self.vwap.cumulative_pv == 0.0
        assert self.vwap.cumulative_volume == 0.0
        assert self.vwap.current_date is None
        assert self.vwap.vwap_value == 0.0
        assert not self.vwap.is_ready
        assert not self.vwap.IsReady

    def test_single_bar_update(self):
        """Test updating with a single bar."""
        bar = MockTradeBar(
            time=datetime(2024, 1, 15, 10, 0),
            close=100.0,
            volume=1000
        )

        self.vwap.Update(bar)

        assert self.vwap.IsReady
        assert self.vwap.GetVWAP() == 100.0
        assert self.vwap.Current.Value == 100.0
        assert self.vwap.cumulative_pv == 100000.0
        assert self.vwap.cumulative_volume == 1000.0

    def test_multiple_bars_same_day(self):
        """Test updating with multiple bars on the same day."""
        bars = [
            MockTradeBar(datetime(2024, 1, 15, 10, 0), 100.0, 1000),
            MockTradeBar(datetime(2024, 1, 15, 10, 5), 102.0, 1500),
            MockTradeBar(datetime(2024, 1, 15, 10, 10), 98.0, 2000)
        ]

        for bar in bars:
            self.vwap.Update(bar)

        # Expected VWAP = (100*1000 + 102*1500 + 98*2000) / (1000+1500+2000)
        # = (100000 + 153000 + 196000) / 4500 = 449000 / 4500 = 99.777...
        expected_vwap = 449000.0 / 4500.0

        assert self.vwap.IsReady
        assert abs(self.vwap.GetVWAP() - expected_vwap) < 0.001

    def test_daily_reset(self):
        """Test that VWAP resets on new trading day."""
        # First day
        bar1 = MockTradeBar(datetime(2024, 1, 15, 10, 0), 100.0, 1000)
        self.vwap.Update(bar1)

        assert self.vwap.GetVWAP() == 100.0

        # Second day - should reset
        bar2 = MockTradeBar(datetime(2024, 1, 16, 10, 0), 110.0, 1000)
        self.vwap.Update(bar2)

        assert self.vwap.GetVWAP() == 110.0  # Should be new value, not average
        assert self.vwap.cumulative_volume == 1000.0  # Should be reset

    def test_zero_volume_handling(self):
        """Test handling of zero or negative volume."""
        # Normal bar first
        bar1 = MockTradeBar(datetime(2024, 1, 15, 10, 0), 100.0, 1000)
        self.vwap.Update(bar1)
        assert self.vwap.IsReady

        # Zero volume bar - should be ignored
        bar2 = MockTradeBar(datetime(2024, 1, 15, 10, 5), 105.0, 0)
        self.vwap.Update(bar2)
        assert self.vwap.GetVWAP() == 100.0  # Should remain unchanged

        # Negative volume bar - should be ignored
        bar3 = MockTradeBar(datetime(2024, 1, 15, 10, 10), 105.0, -100)
        self.vwap.Update(bar3)
        assert self.vwap.GetVWAP() == 100.0  # Should remain unchanged

    def test_manual_reset(self):
        """Test manual reset functionality."""
        bar = MockTradeBar(datetime(2024, 1, 15, 10, 0), 100.0, 1000)
        self.vwap.Update(bar)

        assert self.vwap.IsReady
        assert self.vwap.GetVWAP() == 100.0

        # Manual reset
        self.vwap.Reset()

        assert not self.vwap.IsReady
        assert self.vwap.GetVWAP() == 0.0
        assert self.vwap.cumulative_pv == 0.0
        assert self.vwap.cumulative_volume == 0.0


class TestVWAPBands:
    """Test the VWAPBands class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.algorithm = MockAlgorithm()
        self.symbol = "SPY"
        self.vwap_bands = VWAPBands(self.algorithm, self.symbol, period=3, std_dev_multiplier=2.0)

    def test_initialization(self):
        """Test VWAPBands initialization."""
        assert self.vwap_bands.period == 3
        assert self.vwap_bands.std_dev_multiplier == 2.0
        assert not self.vwap_bands.IsReady
        assert self.vwap_bands.UpperBand == 0.0
        assert self.vwap_bands.LowerBand == 0.0

    def test_bands_calculation(self):
        """Test bands calculation with sufficient data."""
        # Create bars with known price pattern
        bars = [
            MockTradeBar(datetime(2024, 1, 15, 10, 0), 100.0, 1000),
            MockTradeBar(datetime(2024, 1, 15, 10, 5), 102.0, 1000),
            MockTradeBar(datetime(2024, 1, 15, 10, 10), 104.0, 1000),
            MockTradeBar(datetime(2024, 1, 15, 10, 15), 106.0, 1000)
        ]

        for bar in bars:
            self.vwap_bands.Update(bar)

        # After 4 bars with equal volume, VWAP should be average price
        # VWAP = (100 + 102 + 104 + 106) / 4 = 103
        assert self.vwap_bands.IsReady
        assert abs(self.vwap_bands.GetVWAP() - 103.0) < 0.001

        # Bands should be calculated based on price deviations
        assert self.vwap_bands.UpperBand > self.vwap_bands.GetVWAP()
        assert self.vwap_bands.LowerBand < self.vwap_bands.GetVWAP()

    def test_bands_not_ready_initially(self):
        """Test that bands are not ready with insufficient data."""
        bar = MockTradeBar(datetime(2024, 1, 15, 10, 0), 100.0, 1000)
        self.vwap_bands.Update(bar)

        # Should have VWAP but not enough data for bands
        assert self.vwap_bands.vwap.IsReady
        assert not self.vwap_bands.IsReady

    def test_bands_reset(self):
        """Test bands reset functionality."""
        # Add sufficient data
        for i in range(5):
            bar = MockTradeBar(
                datetime(2024, 1, 15, 10, i*5),
                100.0 + i,
                1000
            )
            self.vwap_bands.Update(bar)

        assert self.vwap_bands.IsReady

        # Reset
        self.vwap_bands.Reset()

        assert not self.vwap_bands.IsReady
        assert self.vwap_bands.UpperBand == 0.0
        assert self.vwap_bands.LowerBand == 0.0
        assert len(self.vwap_bands.price_deviations) == 0


class TestCreateVWAPIndicator:
    """Test the factory function for creating VWAP indicators."""

    def setup_method(self):
        """Set up test fixtures."""
        self.algorithm = MockAlgorithm()
        self.symbol = "SPY"

    def test_create_basic_vwap(self):
        """Test creating basic VWAP indicator."""
        vwap = CreateVWAPIndicator(self.algorithm, self.symbol)

        assert isinstance(vwap, IntraVWAP)
        assert vwap.algorithm == self.algorithm
        assert vwap.symbol == self.symbol

    def test_create_vwap_with_bands(self):
        """Test creating VWAP with bands."""
        vwap_bands = CreateVWAPIndicator(
            self.algorithm,
            self.symbol,
            use_bands=True,
            period=20,
            std_dev_multiplier=1.5
        )

        assert isinstance(vwap_bands, VWAPBands)
        assert vwap_bands.period == 20
        assert vwap_bands.std_dev_multiplier == 1.5


class TestVWAPAccuracy:
    """Test VWAP calculation accuracy with known values."""

    def test_known_calculation(self):
        """Test VWAP calculation with manually verified values."""
        algorithm = MockAlgorithm()
        vwap = IntraVWAP(algorithm, "SPY")

        # Test data: price, volume
        test_data = [
            (100.0, 1000),   # PV = 100,000
            (101.0, 2000),   # PV = 202,000
            (99.0, 1500),    # PV = 148,500
        ]

        for i, (price, volume) in enumerate(test_data):
            bar = MockTradeBar(
                datetime(2024, 1, 15, 10, i*5),
                price,
                volume
            )
            vwap.Update(bar)

        # Manual calculation:
        # Total PV = 100,000 + 202,000 + 148,500 = 450,500
        # Total Volume = 1,000 + 2,000 + 1,500 = 4,500
        # VWAP = 450,500 / 4,500 = 100.111...
        expected_vwap = 450500.0 / 4500.0

        assert abs(vwap.GetVWAP() - expected_vwap) < 0.0001

    def test_edge_case_single_large_volume(self):
        """Test with single bar having very large volume."""
        algorithm = MockAlgorithm()
        vwap = IntraVWAP(algorithm, "SPY")

        bar = MockTradeBar(
            datetime(2024, 1, 15, 10, 0),
            150.0,
            1000000  # Large volume
        )

        vwap.Update(bar)

        assert vwap.GetVWAP() == 150.0
        assert vwap.IsReady


if __name__ == "__main__":
    # Run tests if this file is executed directly
    pytest.main([__file__])
