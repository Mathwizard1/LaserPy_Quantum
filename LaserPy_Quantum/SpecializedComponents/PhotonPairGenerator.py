from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from dataclasses import dataclass

from numpy import (
    array, ndarray, ones, clip,
    sinc,
    pi
)

from ..Components.Component import DataComponent, TimeComponent

from ..QuantumOptics.Entangler import QuantumEntangler, QuantumStateModel

from ..utils.RefractiveMaterials import OPTICAL_POLARIZATION_AXIS

from ..Constants import UniversalConstants, LaserPyConstants, ERR_TOLERANCE, RND_GEN

from ..Photon import Photon, Empty_Photon

if TYPE_CHECKING:
    from ..Components.Component import Clock

    from .Laser import Laser

    from ..utils.RefractiveMaterials import RefractiveMaterial

class PhotonPairGeneratorCrystal(DataComponent, TimeComponent):
    """
    PhotonPairGeneratorCrystal class
    """

    SPDC_TYPE = Literal['0', 'I', 'II']

    @dataclass(slots= True)
    class ParametricTriple:
        pump: OPTICAL_POLARIZATION_AXIS
        signal: OPTICAL_POLARIZATION_AXIS
        idler: OPTICAL_POLARIZATION_AXIS

    def _setup(self):
        # PhotonPairGeneratorCrystal Specific Constants
        self._deff = LaserPyConstants.get('deff')

    def __init__(self, refractive_material: RefractiveMaterial, spdc_type: PhotonPairGeneratorCrystal.SPDC_TYPE= 'II', crystal_length: float|None = None, poling_period: float|None = None, gaussian_dimension: Literal[1, 2] = 1, name: str = "default_photon_pair_generator_crystal"):
        super().__init__(name)

        self.delta_K = ERR_TOLERANCE
        self.pair_rate = ERR_TOLERANCE

        self.photon: Photon = Empty_Photon
        self.signal: Photon = Empty_Photon
        self.idler: Photon = Empty_Photon

        # Data storage
        self._simulation_data = {'delta_K':[], 'pair_rate':[]}
        self._simulation_data_units = {'delta_K':r" $(rad/m)$", 'pair_rate':r" $(1/s)$"}
        self._default_plot_functions()

        self._refractive_material = refractive_material
            
        # Polarization conventions based on SPDC type
        self._spdc_type = spdc_type

        if(self._spdc_type == '0'):
            self._polarizations = PhotonPairGeneratorCrystal.ParametricTriple('V', 'V', 'V')
        elif(self._spdc_type == 'I'):
            self._polarizations = PhotonPairGeneratorCrystal.ParametricTriple('V', 'H', 'H')
        else:
            self._polarizations = PhotonPairGeneratorCrystal.ParametricTriple('V', 'V', 'H')

        if(crystal_length is None):
            crystal_length = LaserPyConstants.get('Crystal_length')
        self._crystal_length = crystal_length 
        self._poling_period = poling_period    

        # Corresponding gaussian JSA
        if(gaussian_dimension == 1):
            self._gaussian_JSA =  self._1Dgaussian_JSA
        else:
            self._gaussian_JSA =  self._2Dgaussian_JSA

        # Pump Laser
        self._pump_laser: Laser | None = None

    def _QS(self):
        state = array([0, 0, 0, 0], dtype= complex)
        if(self._spdc_type == '0'):
            state[3] = 1.0
        elif(self._spdc_type == 'I'):
            state[0] = 1.0
        else:
            state[1] = state[2] = (0.5) ** 0.5
        return QuantumStateModel(2, state)

    def _group_index(self, wavelength: float, polarization: OPTICAL_POLARIZATION_AXIS):
        ng = self._refractive_material.n(wavelength, polarization) - wavelength * self._refractive_material.dn_dwavelength(wavelength, polarization)
        return ng

    def _phase_matching_bandwidth(self, photon: Photon):
        degenerate_wavelength = 2 * photon.wavelength

        # Group indices for signal and idler
        ng_s = self._group_index(degenerate_wavelength, self._polarizations.signal)
        ng_i = self._group_index(degenerate_wavelength, self._polarizations.idler)

        # Crystal Phase-Matching Bandwidth
        sigma_wavelength = 0.88 * (degenerate_wavelength ** 2) / (2.355 * self._crystal_length * abs(ng_s - ng_i))
        sigma_omega_pm = (2 * pi * UniversalConstants.C.value / (degenerate_wavelength ** 2)) * sigma_wavelength
        
        return sigma_omega_pm

    def _pump_bandwidth(self) -> float:
        if self._pump_laser: 
            return self._pump_laser.get_pump_bandwidth()
        return ERR_TOLERANCE

    def _1Dgaussian_JSA(self, photon: Photon) -> tuple[float, float]:
        sigma_omega_pm = self._phase_matching_bandwidth(photon)

        # Combine pump and phase-matching widths
        sigma_omega_s = (sigma_omega_pm ** 2 + self._pump_bandwidth() ** 2) ** 0.5

        # 1D
        # Sample signal frequency
        omega_s = RND_GEN.normal(loc= 0.5 * photon.frequency, scale= sigma_omega_s)
        omega_i = photon.frequency - omega_s
        return omega_s, omega_i

    def _2Dgaussian_JSA(self, photon: Photon) -> tuple[float, float]:
        sigma_omega_pm = self._phase_matching_bandwidth(photon)

        # 2D
        # Fluctuation in the total energy sum
        delta_omega_sum = RND_GEN.normal(loc=0.0, scale=self._pump_bandwidth())

        # Fluctuation in the frequency asymmetry
        delta_omega_diff = RND_GEN.normal(loc=0.0, scale=sigma_omega_pm)

        omega_s = (0.5 * photon.frequency) + (delta_omega_sum + delta_omega_diff) / 2.0
        omega_i = (0.5 * photon.frequency) + (delta_omega_sum - delta_omega_diff) / 2.0
        return omega_s, omega_i

    def set_laser(self, laser: Laser):
        self._pump_laser = laser

    def simulate(self, clock: Clock, photon: Photon):
        #return super().simulate(args)
        if self._spdc_type == 'II':
            if (RND_GEN.random() < 0.5):
                self._polarizations.signal, self._polarizations.idler = 'V', 'H'
            else:
                self._polarizations.signal, self._polarizations.idler = 'H', 'V'

        omega_s, omega_i = self._gaussian_JSA(photon)

        self.photon = Photon.from_photon(photon)
        signal_photon = Photon(frequency= omega_s)
        idler_photon = Photon(frequency= omega_i)

        # Phase dependent terms
        np = self._refractive_material.n(photon.wavelength, self._polarizations.pump)
        ns = self._refractive_material.n(signal_photon.wavelength, self._polarizations.signal)
        ni = self._refractive_material.n(idler_photon.wavelength, self._polarizations.idler)
        
        self.delta_K = (np * photon.frequency - ns * signal_photon.frequency - ni * idler_photon.frequency) / UniversalConstants.C.value
        if(self._poling_period): self.delta_K -= 2 * pi / self._poling_period

        # np.sinc(x) = sin(pi * x) / (pi * x)
        phase_term = sinc(self.delta_K * self._crystal_length / (2 * pi)) ** 2

        field_term = (self._deff * self._crystal_length * photon.amplitude / UniversalConstants.C.value) ** 2 / (2 * UniversalConstants.EPSILON_0.value) * (omega_s * omega_i / (np * ns * ni))
        self.pair_rate = field_term * phase_term

        self.signal = signal_photon
        self.idler = idler_photon

        # Experimental
        return

        # Actual Pair generation
        # Needs to be modelled

        # Other Photon data
        signal_photon.photon_number = N_pairs
        idler_photon.photon_number = N_pairs

        # Global state initialization
        QuantumEntangler((signal_photon, idler_photon), self._QS())

    def input_port(self):
        #return super().input_port()
        kwargs = {'clock':None, 'photon': None}
        return kwargs