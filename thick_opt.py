import matplotlib.pyplot as plt
import numpy as np
from calctemp import calctemp

tempData = np.load('temp597.npy')
Xloop = np.arange(0.005, 0.1, 0.001)  # range of thickness vals
tMax = 4000 
nx = 50
target_u = 150  # target max temp
dx = 0.05 / nx 
nt = 2000


# find peak inner temp
peak_inner = np.zeros_like(Xloop)
for i, xMax in enumerate(Xloop): 
    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'crank', tempData)
    peak_inner[i] = np.max(u[:, -1])

# find closest to target temp
best_idx = np.argmin(np.abs(peak_inner - target_u))
best_xMax = Xloop[best_idx]
best_temp = peak_inner[best_idx]
print(str(best_xMax) + " m thickness gives peak inner temp of " + str(best_temp) + " °C")


# plot the result and mark the best thickness
plt.figure()
plt.plot(Xloop, peak_inner, label="Crank-Nicolson")
plt.scatter([best_xMax], [best_temp], color='red', zorder=5,
            label=f"Best thickness {best_xMax:.4f} m")
plt.axhline(target_u, color='gray', linestyle='--', label=f"Target {target_u}°C")
plt.xlabel("Tile thickness xMax (m)")
plt.ylabel("Inner surface temperature (°C)")
plt.title("Inner surface temperature vs tile thickness")
plt.legend()
plt.grid()
plt.show()