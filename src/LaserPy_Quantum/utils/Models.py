from __future__ import annotations

from dataclasses import dataclass

@dataclass(frozen= True, slots= True)
class SellmeierModel:
    """
    SellmeierModel class.
    It uses coefficients of wavelength in microns.
    """
    _coeffs: tuple[float, ...]

    def _func(self, wavelength: float) -> float:
        A, B, C, D = self._coeffs

        # Convert meters to microns
        wavelength2 = (wavelength * 1e6) ** 2

        # micron units
        n2 = A + B / (wavelength2 - C) - D * wavelength2
        return (n2 ** 0.5)
    
    def _dfunc(self, wavelength: float) -> float:
        A, B, C, D = self._coeffs

        # Convert meters to microns
        wavelength_um = wavelength * 1e6

        # micron units
        dn_um = - (B * wavelength_um / (wavelength_um ** 2 - C) ** 2 + D * wavelength_um) / self._func(wavelength)
        dn = dn_um * 1e6    # derivative has 1/lambda unit so micron to meters
        return dn