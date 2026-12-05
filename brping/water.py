#!/usr/bin/env python3

# water.py
# Estimate acoustic properties of water, such as the speed of sound, from
# measurable water properties (depth, temperature and salinity).

import warnings

## Representative salinities (in parts per thousand, ppt) for common water types,
# following the ranges in the Blue Robotics speed of sound calculator:
# https://bluerobotics.com/learn/speed-of-sound-in-water-calculator/#salinity-estimation
# - freshwater (ponds, lakes, rivers): 0 - 0.5 ppt
# - brackish (estuaries, mangrove swamps, brackish seas): 0.5 - 30 ppt
# - seawater (average ocean surface): ~35 ppt
# @todo Estimate sea surface salinity from a location (e.g. with NASA's global salinity data)
SALINITY_BY_WATER_TYPE = {
    "freshwater": 0.0,
    "brackish": 15.0,
    "seawater": 35.0,
}

## Range of validity of the Coppens (1981) equation, as (min, max)
COPPENS_DEPTH_RANGE = (0.0, 4000.0)  # m
COPPENS_TEMPERATURE_RANGE = (0.0, 35.0)  # degrees Celsius
COPPENS_SALINITY_RANGE = (0.0, 45.0)  # ppt


##
# @brief Estimate the salinity of a type of water
#
# @param water_type: one of the keys of SALINITY_BY_WATER_TYPE
# ("freshwater", "brackish" or "seawater"). Case, spaces, dashes and
# underscores are ignored, so e.g. "Fresh water" and "sea-water" also work.
#
# @return The representative salinity of that water type, in parts per thousand (ppt)
def estimate_salinity_from_type(water_type):
    key = str(water_type).lower().replace(" ", "").replace("-", "").replace("_", "")
    try:
        return SALINITY_BY_WATER_TYPE[key]
    except KeyError:
        raise ValueError("Unknown water type {0!r}, expected one of: {1}".format(
            water_type, ", ".join(SALINITY_BY_WATER_TYPE))) from None


def _warn_if_out_of_range(name, value, valid_range, units):
    low, high = valid_range
    if not low <= value <= high:
        warnings.warn("{0} of {1} {2} is outside the {3} to {4} {2} range of validity of the "
                      "speed of sound equation, the estimate may be inaccurate".format(
                          name, value, units, low, high), stacklevel=3)


##
# @brief Estimate the speed of sound in water with the Coppens (1981) equation
#
# Coppens, A. B. (1981). Simple equations for the speed of sound in Neptunian waters.
# The Journal of the Acoustical Society of America, 69(3), 862-863.
# https://doi.org/10.1121/1.385486
#
# The equation is valid for depths of 0 to 4000 m, temperatures of 0 to 35 degrees Celsius
# and salinities of 0 to 45 ppt, so it covers fresh, brackish and sea water.
# A warning is issued for inputs outside that range (the estimate is still returned).
# Within that range it agrees with the UNESCO (Chen and Millero) algorithm to within about 1 m/s.
# See also: http://resource.npl.co.uk/acoustics/techguides/soundseawater/underlying-phys.html
#
# @param depth: depth below the water surface, in metres
# @param temperature: water temperature, in degrees Celsius
# @param salinity: water salinity, in parts per thousand (ppt).
# See estimate_salinity_from_type() if it hasn't been measured.
#
# @return The estimated speed of sound, in m/s.
# Multiply by 1000 for devices that expect mm/s, e.g. Ping1D.set_speed_of_sound().
def estimate_sound_speed(depth, temperature, salinity):
    _warn_if_out_of_range("Depth", depth, COPPENS_DEPTH_RANGE, "m")
    _warn_if_out_of_range("Temperature", temperature, COPPENS_TEMPERATURE_RANGE, "degC")
    _warn_if_out_of_range("Salinity", salinity, COPPENS_SALINITY_RANGE, "ppt")

    D = depth / 1000  # km
    t = temperature / 10
    dS = salinity - 35

    c_0St = (1449.05 + 45.7 * t - 5.21 * t**2 + 0.23 * t**3
             + (1.333 - 0.126 * t + 0.009 * t**2) * dS)
    return (c_0St + (16.23 + 0.253 * t) * D + (0.213 - 0.1 * t) * D**2
            + (0.016 + 0.0002 * dS) * dS * t * D)

