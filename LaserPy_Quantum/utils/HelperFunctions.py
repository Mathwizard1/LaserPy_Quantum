from __future__ import annotations

from typing import TYPE_CHECKING

from numpy import (
    ndarray,
    array, mod, mean,
    pi
)
        
########## Circulator Dependency Resolved ##########
if TYPE_CHECKING:
    from ..SpecializedComponents.Laser import Laser

def get_time_delay_phase_correction(laser: Laser, time_delay: float):
    """
    Calculate the phase correction for a given time delay.

    Parameters
    ----------
    laser : Laser
        Laser instance for which we want the phase correction
    time_delay : float

    Returns
    -------
    float
        Phase correction in radians in the range [-pi, pi)
    """
    phase_correction:float = mod(laser._free_running_freq * time_delay, 2 * pi) - pi
    return phase_correction