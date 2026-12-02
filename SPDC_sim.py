from src.LaserPy_Quantum import Clock
from src.LaserPy_Quantum import Connection, Simulator
from src.LaserPy_Quantum import (
    StaticWave,
    ArbitaryWaveGenerator
)
from src.LaserPy_Quantum import CurrentDriver
from src.LaserPy_Quantum import Laser

from src.LaserPy_Quantum.instruments import SinglePhotonDetector

from src.LaserPy_Quantum.instruments.PhotonPairGenerator import PhotonPairGeneratorCrystal
from src.LaserPy_Quantum.utils.RefractiveMaterials import Birefringent
from src.LaserPy_Quantum.utils.Models import SellmeierModel

from LaserPy_Quantum import Photon

from src.LaserPy_Quantum.instruments.SimpleDevices import SPDCFilter

from src.LaserPy_Quantum.utils.DisplayFunctions import (
    fast_scatter
)

from numpy import pi, exp
import matplotlib.pyplot as plt

############################################################################
# Switch Laser Type

from src.LaserPy_Quantum.Constants import UniversalConstants, LaserPyConstants
LaserPyConstants.load_from_json("SPDC_Constants.json")

############################################################################

# Control Constants (all in SI units)
dt = 1e-9
step = 1e-6
sampling_rate = 10

# Current Constants
I_th = 0.0178
MASTER_BASE_DC = 5 * I_th

# Steady above lasing current
mBase = StaticWave("mBase", MASTER_BASE_DC)

AWG = ArbitaryWaveGenerator()
AWG.set(mBase)

############################################################################

BBO = Birefringent(
    SellmeierModel((2.7359,0.01878,0.01822,0.01354)),
    SellmeierModel((2.3753,0.01224,0.01667,0.01516)),
    crystal_angle= 0.84,
    name="BBO"
)

SPDC = PhotonPairGeneratorCrystal(
    refractive_material= BBO,
    spdc_type= 'II',
    gaussian_dimension= 2
)

SPDC_filter = SPDCFilter()

############################################################################

def crystal_angle_test():
    pump = Photon(
        frequency = 2 * pi * UniversalConstants.C.value/ 405e-9,
        field = 2.7102e6 * exp(1j * 0.71),
        photon_number = 2.1511e5
    )

    BBO = Birefringent(
        SellmeierModel((2.7359,0.01878,0.01822,0.01354)),
        SellmeierModel((2.3753,0.01224,0.01667,0.01516)),
        name="BBO"
    )

    SPDC = PhotonPairGeneratorCrystal(
        refractive_material= BBO,
        spdc_type= 'II',
    )

    sample_clock = Clock(dt)

    SPDC.reset(True)

    del_theta = 0.01
    theta = 0.0
    while(theta < 1):
        BBO.set(theta)
        SPDC.simulate(sample_clock, pump)
        SPDC.store_data()
        theta += del_theta

    delta_K = SPDC.get_data()['delta_K']
    print("Best crystal angle theta:", abs(delta_K).argmin() * del_theta)
    exit(0)

#crystal_angle_test()
############################################################################

current_driver = CurrentDriver(AWG)
current_driver.set(mBase)

laser = Laser(name= "pump_laser")
SPD = SinglePhotonDetector()

simulator_clock = Clock(dt, sampling_rate)
simulator = Simulator(simulator_clock)
simulator.simulation_clock.set(5 * step) # Steady state simulation

simulator.set((
    Connection(simulator_clock, current_driver),
    Connection(current_driver, laser),
    #Connection(laser, SPD),
    Connection(laser, SPDC),
    Connection(SPDC, SPDC_filter),
))

simulator.reset(True)

simulator.simulate()
time_data = simulator.get_data()

laser.display_data(time_data)
#SPD.display_data(time_data)
############################################################################
simulator.reset_data()

simulator.simulation_clock.set(10 * step)

# Laser and SPD do not store data
laser.reset(False)
SPD.reset(False)

SPDC.set_laser(laser)

simulator.simulate()
time_data = simulator.get_data()

SPDC.display_data(time_data)

SPDC_data = SPDC_filter.get_data()
#print(SPDC_data.keys())

fast_scatter(SPDC_data['omega_s'],SPDC_data['omega_i'])