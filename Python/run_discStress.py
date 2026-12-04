"""
This script uses the Disc class from the discstress module to calculate
the stress distribution on a turbomachinery disc. 

Inputs required are:
- Bore radius.
- Rim radius.
- Rim radial stress.
    This is from the blading centrifugal stress.
- Bore radial stress
    This is usually zero for a hollow bore, but could be non-zero 
    if the disk is shrunk-fitted onto a shaft.
- Disk material density.
- Material Poisson's ratio.
- Disk angular velocity. 
- Material Young's Modulus.
    This can be a value or given as a function of temperature.
- Material thermal expansion coefficient.
    This can be a value or given as a function of temperature.
- Disk thickness distribution with radius.
    Given as a numpy 2-column array. First column is radius, 
    second column is thickness. Radius in ascending order (lower first). 
- Disk temperature distribution with radius. 
    This can be given in the same format as the thickness distribution, 
    but it does not be to defined at the same radii as it will be interpolated.
    If no temperature distribution is known but the bore and rim temperatures are known, 
    these can be given as tuple, (boreTemp, rimTemp), and a fifth-law temperature law
    will be assumed. This is a common design assumption. 
- Number of rings to be used for discretization of the disk. 

Ferrer-Vidal, 2026
ferrervl@erau.edu
"""

from discstress import Disc
import numpy as np

"""
$$$$$$$$$$$$$$
    INPUTS
$$$$$$$$$$$$$$
"""

"""
Disc properties
"""
boreRadius=0.0146 # m
rimRadius=0.136 # m
rimStress= 93*1E6 #Pa
boreStress= 0.0 # Pa (Only arises if "shrink-fitting")
rho=8193.27 # kg/m3
nu=0.32 # Poisson's ratio
omega=22213.97*1.2*np.pi/30 # rad/s
#youngsMod = lambda TdegC: (-0.0727*TdegC+212.04)*1E9 # Pa. Youngs modulus as a function of temperature (could be constant as well).
#thermExp = lambda TdegC: (0.0073*TdegC + 9.6201)*1E-6 # [1/°C]. Thermal expansion coeff. as a func. of temp. (could be constant as well).

youngsMod = lambda TdegC: (-0.0546 * TdegC + 202.83) * 1E9  # Pa. Young's modulus as a function of temperature
thermExp = lambda TdegC: (0.0040 * TdegC + 12.68) * 1E-6    # [1/°C]. Thermal expansion coeff. as a func. of temp.


"""
Thickness and temperature distributions.
"""
# Note that the radii for the two distributions does not need to be the same. 
radii = np.array([0.0146, 0.0300, 0.0550, 0.1150, 0.1260, 0.1360])
#radii = np.array([0.0147, 0.0287, 0.0340, 0.117, 0.126, 0.136])

thick = np.array([0.0480, 0.0420, 0.0160, 0.0090, 0.0200, 0.0200])



#radii = np.array([0.0147, 0.0287, 0.0340, 0.117, 0.126, 0.136])
#thick = np.array([0.01928, 0.01928, 0.0058, 0.0058, 0.0289, 0.0289])

temp = np.array([380, 410, 450, 560, 620, 700]) # C (653 K to 943 K)

thickDist = np.column_stack((radii, thick))
tempDist = np.column_stack((radii, temp))

"""
Discretization & filename for output.
"""
numrings=100
outFileName="disc_hpt.csv"


"""
$$$$$$$$$$$$$$
    INSTANTIATE DISC, SOLVE, AND WRITE DATA
$$$$$$$$$$$$$$
"""


disc=Disc(boreRadius, rimRadius, rho, omega, rimStress, boreStress, youngsMod, thermExp, nu, thickDist, tempDist, numrings)
disc.write(outFileName)

import matplotlib.pyplot as plt
from matplotlib import cm
from matplotlib.colors import Normalize
import pandas as pd

# ==========================================
# 1. LOAD STRESS RESULTS FROM test.csv
# ==========================================
# Reads your output CSV (auto-detects radius and von Mises/hoop/radial stress columns)
df = pd.read_csv(outFileName)
cols_lower = [c.lower().strip() for c in df.columns]

def find_col(keywords):
    for kw in keywords:
        for orig, low in zip(df.columns, cols_lower):
            if kw in low:
                return df[orig].to_numpy()
    return None

r_csv = find_col(['rad', 'r_', 'r (', 'r['])
if r_csv is None:
    r_csv = df.iloc[:, 0].to_numpy()

# Convert radius to meters if CSV saved it in mm
if np.max(r_csv) > 5.0:
    r_csv = r_csv / 1000.0

vm_csv   = find_col(['mises', 'vm', 'equiv'])
hoop_csv = find_col(['hoop', 'theta', 'tang'])
rad_csv  = find_col(['radial', 'sig_r', 's_r'])

# Convert Pa to MPa if values are > 1e5
def to_mpa(arr):
    if arr is None:
        return None
    return arr / 1e6 if np.max(np.abs(arr)) > 1e5 else arr

vm_mpa   = to_mpa(vm_csv)
hoop_mpa = to_mpa(hoop_csv)
rad_mpa  = to_mpa(rad_csv)

# Fallback if CSV column naming differs: interpolate onto r_grid
r_grid = np.linspace(boreRadius, rimRadius, numrings)
t_grid = np.interp(r_grid, thickDist[:, 0], thickDist[:, 1])
T_grid = np.interp(r_grid, tempDist[:, 0], tempDist[:, 1])
vm_grid = np.interp(r_grid, r_csv, vm_mpa) if vm_mpa is not None else np.zeros_like(r_grid)

r_mm  = r_grid * 1000.0
z_top = (t_grid / 2.0) * 1000.0
z_bot = -(t_grid / 2.0) * 1000.0

# ==========================================
# 2. CREATE 3-PANEL ENGINEERING FIGURE
# ==========================================
fig = plt.figure(figsize=(16, 5.2), facecolor='white')

# --- PANEL 1: 2D Cross-Section Colored by Concentrated von Mises Stress ---
ax1 = fig.add_subplot(1, 2, 1)

# Create 2D (z, r) mesh on upper and lower disk cross-sections for smooth color contour
nz = 30
Z_up = np.linspace(z_bot, z_top, nz)          # shape (nz, numrings)
R_up = np.tile(r_mm, (nz, 1))
VM_2D = np.tile(vm_grid, (nz, 1))

# Plot upper and lower cross-section stress contours
cf1 = ax1.contourf(Z_up, R_up, VM_2D, levels=40, cmap='jet')
ax1.contourf(Z_up, -R_up, VM_2D, levels=40, cmap='jet')

# Draw crisp black outline around both cross-section halves
z_poly = np.concatenate([z_top, z_bot[::-1]])
r_poly = np.concatenate([r_mm, r_mm[::-1]])
ax1.plot(z_poly, r_poly, color='black', linewidth=1.4)
ax1.plot(z_poly, -r_poly, color='black', linewidth=1.4)
ax1.axhline(0, color='black', linestyle='-.', linewidth=1.1)

# Annotate peak stress location at the bore
max_idx = np.argmax(vm_grid)
ax1.annotate(f"Max: {vm_grid[max_idx]:.1f} MPa\n(Bore Concentration)",
             xy=(0, r_mm[max_idx]), xytext=(12, r_mm[max_idx] + 22),
             arrowprops=dict(arrowstyle='->', color='black', lw=1.2),
             fontsize=8.5, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='black', alpha=0.9))

cbar1 = fig.colorbar(cf1, ax=ax1, shrink=0.82, pad=0.04)
cbar1.set_label('von Mises Stress [MPa]', fontweight='bold')

ax1.set_xlabel('Axial Position, z [mm]', fontweight='bold')
ax1.set_ylabel('Radial Position, r [mm]', fontweight='bold')
ax1.set_title('von Mises Stress Concentration Map', fontweight='bold')
ax1.set_aspect('equal', adjustable='datalim')
ax1.set_ylim([-rimRadius * 1150, rimRadius * 1150])
ax1.grid(True, linestyle='--', alpha=0.4)

# --- PANEL 2: Radial Stress Distribution Curves ---
ax2 = fig.add_subplot(1, 2, 2)
r_csv_mm = r_csv * 1000.0

if vm_mpa is not None:
    ax2.plot(r_csv_mm, vm_mpa, color='crimson', linewidth=2.2, label='von Mises Stress')
if hoop_mpa is not None:
    ax2.plot(r_csv_mm, hoop_mpa, color='navy', linestyle='--', linewidth=1.8, label='Hoop Stress ($\\sigma_\\theta$)')
if rad_mpa is not None:
    ax2.plot(r_csv_mm, rad_mpa, color='teal', linestyle='-.', linewidth=1.8, label='Radial Stress ($\\sigma_r$)')

# Reference yield strength line for Inconel 718 at bore (~960 MPa)
ax2.axhline(960, color='darkorange', linestyle=':', linewidth=1.6, label='Inconel 718 Yield (~960 MPa)')

ax2.set_xlabel('Radius, r [mm]', fontweight='bold')
ax2.set_ylabel('Stress [MPa]', fontweight='bold')
ax2.set_title('Stress Profile vs. Radius', fontweight='bold')
ax2.grid(True, linestyle='--', alpha=0.5)
ax2.legend(loc='best', fontsize=8.5)



plt.tight_layout()
plt.show()
