from __future__ import annotations

from typing import Any, Literal

from numpy import (
    cos, sin
)

from .Models import SellmeierModel

OPTICAL_POLARIZATION_AXIS = Literal['H', 'V']

class RefractiveMaterial:
    def __init__(self, name: str="default_refractive_material") -> None:
        self.name = name

    def n(self, wavelength: float, material_axis= None) -> Any: ...

    def dn_dwavelength(self, wavelength: float, material_axis= None) -> Any: ...

class Isotropic(RefractiveMaterial):
    def __init__(self, refractive: SellmeierModel, name="default_isotropic_material"):
        super().__init__(name)

        self._refractive = refractive

    def n(self, wavelength: float):
        #return super().n(wavelength, material_axis)
        return self._refractive._func(wavelength)

    def dn_dwavelength(self, wavelength: float):
        #return super().dn_dwavelength(wavelength, material_axis)
        return self._refractive._dfunc(wavelength)

class Birefringent(RefractiveMaterial):
    def __init__(self, ordinary: SellmeierModel, extraordinary: SellmeierModel, crystal_angle=0.0, name="default_birefringent_material"):
        super().__init__(name)

        self._ordinary = ordinary
        self._extraordinary = extraordinary

        self._crystal_angle_sin2 = sin(crystal_angle) ** 2
        self._crystal_angle_cos2 = cos(crystal_angle) ** 2

    def set(self, crystal_angle:float):
        self._crystal_angle_sin2 = sin(crystal_angle) ** 2
        self._crystal_angle_cos2 = cos(crystal_angle) ** 2

    def n(self, wavelength: float, material_axis: OPTICAL_POLARIZATION_AXIS|None= None):
        #return super().n(wavelength, material_axis)
        if(material_axis == 'H'):
            return self._ordinary._func(wavelength)
        elif(material_axis == 'V'):
            no = self._ordinary._func(wavelength)
            ne = self._extraordinary._func(wavelength)
            neff = (ne * no) / (self._crystal_angle_cos2 * (no ** 2) + self._crystal_angle_sin2 * (ne ** 2)) ** 0.5
            return neff
        return (self._ordinary._func(wavelength), self._extraordinary._func(wavelength))
    
    def dn_dwavelength(self, wavelength: float, material_axis: OPTICAL_POLARIZATION_AXIS|None= None):
        #return super().dn_dwavelength(wavelength, material_axis)
        if(material_axis == 'H'):
            return self._ordinary._dfunc(wavelength)
        elif(material_axis == 'V'):
            no = self._ordinary._func(wavelength)
            ne = self._extraordinary._func(wavelength)

            dno = self._ordinary._dfunc(wavelength)
            dne = self._extraordinary._dfunc(wavelength)
            dneff = ((self._crystal_angle_cos2 * dne) * (no ** 3) + (self._crystal_angle_sin2 * dno) * (ne ** 3)) / (self._crystal_angle_cos2 * (no ** 2) + self._crystal_angle_sin2 * (ne ** 2)) ** 1.5 
            return dneff
        return (self._ordinary._dfunc(wavelength), self._extraordinary._dfunc(wavelength))