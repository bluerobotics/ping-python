#!/usr/bin/env python3

# test_water.py
# Tests for the speed of sound estimation in brping.water and PingDevice.estimate_v_sound()
# Run with: python -m unittest discover -s tests -v

import unittest
import warnings

from brping import water
from brping import Ping1D, Ping360, PingDevice


class TestEstimateSoundSpeed(unittest.TestCase):
    def test_coppens_equation(self):
        # At 35 ppt, 0 m and 0 degrees Celsius every term but the constant vanishes
        self.assertAlmostEqual(water.estimate_sound_speed(0, 0, 35), 1449.05, places=9)
        # Hand evaluation of Coppens (1981) at 25 degC, 35 ppt, 1000 m:
        # c(0,35,25) = 1449.05 + 114.25 - 32.5625 + 3.59375 = 1534.33125
        # c(1000,35,25) = 1534.33125 + 16.8625 - 0.037 = 1551.15675
        self.assertAlmostEqual(water.estimate_sound_speed(1000, 25, 35), 1551.15675, places=9)

    def test_mackenzie_check_value(self):
        # Mackenzie (1981), "Nine-term equation for sound speed in the oceans",
        # J. Acoust. Soc. Am. 70(3), 807-812, check value: 1550.744 m/s at 25 degC, 35 ppt, 1000 m
        self.assertAlmostEqual(water.estimate_sound_speed(1000, 25, 35), 1550.744, delta=0.5)

    def test_pure_water_unesco(self):
        # Pure water term of the UNESCO algorithm (Chen and Millero, 1977) at atmospheric pressure,
        # with the ITS-90 coefficients of Wong and Zhu (1995): Cw(0 degC, 0) = C00 = 1402.388 m/s,
        # and Cw(20 degC, 0) = 1482.36 m/s
        self.assertAlmostEqual(water.estimate_sound_speed(0, 0, 0), 1402.388, delta=0.1)
        self.assertAlmostEqual(water.estimate_sound_speed(0, 20, 0), 1482.36, delta=0.1)

    def test_increases_with_water_properties(self):
        base = water.estimate_sound_speed(10, 10, 20)
        self.assertGreater(water.estimate_sound_speed(100, 10, 20), base)
        self.assertGreater(water.estimate_sound_speed(10, 20, 20), base)
        self.assertGreater(water.estimate_sound_speed(10, 10, 30), base)

    def test_valid_range_does_not_warn(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            for depth, temperature, salinity in [(0, 0, 0), (4000, 35, 45), (12.5, 18.2, 0.3)]:
                water.estimate_sound_speed(depth, temperature, salinity)

    def test_out_of_range_warns(self):
        for depth, temperature, salinity in [(-1, 10, 35), (5000, 10, 35), (10, 40, 35),
                                             (10, -2, 35), (10, 10, 50)]:
            with self.assertWarns(UserWarning):
                speed = water.estimate_sound_speed(depth, temperature, salinity)
            self.assertGreater(speed, 1300)


class TestEstimateSalinity(unittest.TestCase):
    def test_water_types(self):
        self.assertEqual(water.estimate_salinity_from_type("freshwater"), 0)
        self.assertEqual(water.estimate_salinity_from_type("brackish"), 15)
        self.assertEqual(water.estimate_salinity_from_type("seawater"), 35)

    def test_name_normalisation(self):
        self.assertEqual(water.estimate_salinity_from_type("Fresh water"), 0)
        self.assertEqual(water.estimate_salinity_from_type("sea-water"), 35)
        self.assertEqual(water.estimate_salinity_from_type("SEA_WATER"), 35)

    def test_unknown_type(self):
        with self.assertRaises(ValueError):
            water.estimate_salinity_from_type("swamp")


class TestDeviceEstimateVSound(unittest.TestCase):
    def test_defaults(self):
        # depth=0 m, temperature=25 degC, seawater salinity
        expected = water.estimate_sound_speed(0, 25, 35)
        for device in (PingDevice(), Ping1D(), Ping360()):
            self.assertEqual(device.estimate_v_sound(), expected)

    def test_remembers_previous_values(self):
        device = Ping1D()
        self.assertEqual(device.estimate_v_sound(depth=10, temperature=12),
                         water.estimate_sound_speed(10, 12, 35))
        # only the salinity changes, depth and temperature are kept
        freshwater = water.estimate_salinity_from_type("freshwater")
        self.assertEqual(device.estimate_v_sound(salinity=freshwater),
                         water.estimate_sound_speed(10, 12, freshwater))
        self.assertEqual(device.estimate_v_sound(), water.estimate_sound_speed(10, 12, freshwater))

    def test_devices_are_independent(self):
        first, second = Ping1D(), Ping1D()
        first.estimate_v_sound(temperature=5)
        self.assertEqual(second.estimate_v_sound(), water.estimate_sound_speed(0, 25, 35))


if __name__ == "__main__":
    unittest.main()
