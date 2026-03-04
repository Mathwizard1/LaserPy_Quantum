from LaserPy_Quantum import Clock
from LaserPy_Quantum import Connection, Simulator
from LaserPy_Quantum import (
    StaticWave,
    ArbitaryWaveGenerator
)
from LaserPy_Quantum import CurrentDriver
from LaserPy_Quantum import Laser

from LaserPy_Quantum.SpecializedComponents import SinglePhotonDetector

from LaserPy_Quantum.SpecializedComponents.PhotonPairGenerator import PhotonPairGeneratorCrystal
from LaserPy_Quantum.utils.RefractiveMaterials import Birefringent, SellmeierFormula

from LaserPy_Quantum import Photon

from LaserPy_Quantum.utils.HelperFunctions import (
    fast_scatter
)

from numpy import pi, exp
import matplotlib.pyplot as plt

############################################################################
# Switch Laser Type

from LaserPy_Quantum.Constants import UniversalConstants, LaserPyConstants
LaserPyConstants.load_from_json("SPDC_Constants.json")

############################################################################

# Control Constants (all in SI units)
dt = 1e-12
t_unit = 1e-9
sampling_rate = 2

# Current Constants
I_th = 0.0178
MASTER_BASE_DC = 5 * I_th

# Steady above lasing current
mBase = StaticWave("mBase", MASTER_BASE_DC)

AWG = ArbitaryWaveGenerator()
AWG.set(mBase)

############################################################################

BBO = Birefringent(
    SellmeierFormula((2.7359,0.01878,0.01822,0.01354)),
    SellmeierFormula((2.3753,0.01224,0.01667,0.01516)),
    crystal_angle= 0.84,
    name="BBO"
)

SPDC = PhotonPairGeneratorCrystal(
    refractive_material= BBO,
    SPDC_type= 'II',
    gaussian_dimension= 2,
)

############################################################################

def crystal_angle_test():
    pump = Photon(
        frequency = 2 * pi * UniversalConstants.C.value/ 405e-9,
        field = 2.7102e6 * exp(1j * 0.71),
        photon_number = 2.1511e5
    )

    BBO = Birefringent(
        SellmeierFormula((2.7359,0.01878,0.01822,0.01354)),
        SellmeierFormula((2.3753,0.01224,0.01667,0.01516)),
        name="BBO"
    )

    SPDC = PhotonPairGeneratorCrystal(
        refractive_material= BBO,
        SPDC_type= 'II',
        gaussian_dimension= 1,
    )

    SPDC.reset(True)

    del_theta = 0.01
    theta = 0.0
    while(theta < 1):
        BBO.set(theta)
        SPDC.simulate(pump)
        SPDC.store_data()
        theta += del_theta

    delta_K = SPDC.get_data()['delta_K']
    print(delta_K)
    print("Best crystal angle theta:", abs(delta_K).argmin() * del_theta)
    exit(0)

#crystal_angle_test()
############################################################################

current_driver = CurrentDriver(AWG)
current_driver.set(mBase)

laser = Laser(name= "pump_laser")
SPD = SinglePhotonDetector()

simulator_clock = Clock(dt, sampling_rate)
simulator_clock.set(t_unit * 5) # Steady state

simulator = Simulator(simulator_clock)

simulator.set((
    Connection(simulator_clock, current_driver),
    Connection(current_driver, laser),
    Connection(laser, SPD),
    Connection(laser, SPDC),
))

simulator.reset(True)

simulator.simulate()
time_data = simulator.get_data()

laser.display_data(time_data)
#SPD.display_data(time_data)
############################################################################
simulator_clock.set(t_unit * 10)

SPDC.set_laser(laser)

simulator.simulate()
time_data = simulator.get_data()

#laser.display_data(time_data)
#SPD.display_data(time_data)
SPDC.display_data(time_data)

SPDC_data = SPDC.get_data()
#print(SPDC_data.keys())


delta_K = SPDC_data['delta_K']

min_scaled_delta_K = (delta_K - delta_K.min()) / (delta_K.max() - delta_K.min())
Z_scaled_delta_K = (delta_K - delta_K.mean()) / delta_K.std()

fast_scatter(SPDC_data['omega_s'],SPDC_data['omega_i'])