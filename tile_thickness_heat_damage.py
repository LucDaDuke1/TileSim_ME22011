import numpy as np
import matplotlib.pyplot as plt
from calctemp import calctemp

tempData = np.load('temp597.npy')

#sim
tMax = 4000        # total time
nt = 2000          # number of timesteps
nx = 50            # spatial steps
xMax = 0.032        # tile thickness

# Undamaged material
k1 = 0.10
rho1 = 1800
c1 = 710

# Damaged material
k2 = 0.20
rho2 = 1700
c2 = 680

# Undamaged
(x, t, u_undamaged) = calctemp(
    tMax, nt, xMax, nx, 'crank',
    tempData, k1, rho1, c1
)

# Damaged
(x, t, u_damaged) = calctemp(
    tMax, nt, xMax, nx, 'crank',
    tempData, k2, rho2, c2
)

inner_undamaged = u_undamaged[:, -1]
inner_damaged = u_damaged[:, -1]

#comparison
plt.figure()
plt.plot(t, inner_undamaged, label='Undamaged')
plt.plot(t, inner_damaged, label='Damaged')
plt.axhline(175, linestyle='--', label='Safety limit (175°C)')
plt.xlabel('Time (s)')
plt.ylabel('Inner surface temperature (°C)')
plt.title('Inner Surface Temperature vs Time')
plt.legend()
plt.grid()
plt.show()

max_undamaged = np.max(inner_undamaged)
max_damaged = np.max(inner_damaged)

print("Max inner temperature (undamaged):", round(max_undamaged, 2), "°C")
print("Max inner temperature (damaged):", round(max_damaged, 2), "°C")


thicknesses = np.linspace(0.02, 0.08, 10)
maxTemps = []

for thick in thicknesses:
    (_, _, u) = calctemp(
        tMax, nt, thick, nx, 'crank',
        tempData, k2, rho2, c2
    )
    maxTemps.append(np.max(u[:, -1]))

# Plot thickness vs temperature
plt.figure()
plt.plot(thicknesses, maxTemps, marker='o')
plt.axhline(175, linestyle='--', label='Safety limit (175°C)')
plt.xlabel('Tile thickness (m)')
plt.ylabel('Max inner temperature (°C)')
plt.title('Effect of Tile Thickness (Damaged Material)')
plt.legend()
plt.grid()
plt.show()

#estimation
for thick, temp in zip(thicknesses, maxTemps):
    if temp < 175:
        print("Minimum safe thickness (approx):", round(thick, 4), "m")
        break
