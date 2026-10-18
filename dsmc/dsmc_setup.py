import math

# Given conditions
P_Torr = 22.0  # average pressure
T_K = 450.0 + 273.15  # temperature in K
# Convert Torr to Pa
P_Pa = P_Torr * 133.322
# Boltzmann constant
k_B = 1.380649e-23  # J/K
# Molecular diameter for H2 (approx)
sigma_H2 = 2.9e-10  # m (collision diameter)
# Number density n = P/(k_B T)
n = P_Pa / (k_B * T_K)
print(f"Number density n = {n:.3e} m^-3")
# Mean free path lambda = 1/(sqrt(2) * pi * sigma^2 * n)
lambda_mfp = 1.0 / (math.sqrt(2) * math.pi * sigma_H2**2 * n)
print(f"Mean free path λ = {lambda_mfp*1e3:.3f} mm")
# Characteristic length: gap = 10.5 mm average
gap_mm = 10.5
Kn = lambda_mfp / (gap_mm * 1e-3)
print(f"Knudsen number Kn = {Kn:.3f}")
# Recommended DSMC cell size: <= lambda/3
cell_size = lambda_mfp / 3.0
print(f"Recommended DSMC cell size = {cell_size*1e3:.3f} mm")
# Mean collision time tau = lambda / v_mean
# Mean speed v_mean = sqrt(8 k_B T / (pi m))
m_H2 = 2.016 * 1.660539e-27  # kg
v_mean = math.sqrt(8 * k_B * T_K / (math.pi * m_H2))
tau = lambda_mfp / v_mean
print(f"Mean collision time τ = {tau*1e9:.3f} ns")
# Recommended time step: <= tau/10
dt = tau / 10.0
print(f"Recommended DSMC time step = {dt*1e9:.3f} ns")
# Particles per cell target
particles_per_cell = 50
print(f"Target simulated particles per cell per species = {particles_per_cell}")
# Example sticking probability from DFT barrier
# Assume activation energy Ea = 0.2 eV for adsorption on Si-H site
Ea_eV = 0.2
Ea_J = Ea_eV * 1.602176634e-19
# Pre-exponential factor A = 1e13 s^-1 typical
A = 1e13
# Rate constant k = A * exp(-Ea/(k_B T))
k = A * math.exp(-Ea_J/(k_B * T_K))
print(f"Example adsorption rate constant k = {k:.3e} s^-1 (Ea={Ea_eV} eV)")
# Impinging flux from pressure: Phi = P / sqrt(2 pi m k_B T)
Phi = P_Pa / math.sqrt(2 * math.pi * m_H2 * k_B * T_K)
print(f"Impinging flux Φ = {Phi:.3e} m^-2 s^-1")
# Adsorption rate per site = S * Phi, assume S=0.5
S = 0.5
rate_site = S * Phi
print(f"Adsorption rate per site (S=0.5) = {rate_site:.3e} m^-2 s^-1")