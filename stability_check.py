import matplotlib.pyplot as plt 
import numpy as np
from calctemp import calctemp

tempData = np.load('temp597.npy') # Load boundary condition data
ntloop = np.arange(40, 1000, 20) # nt = [40, 60, 80, ... , 1000]
tMax = 4000 # Maximum time in s
dt = tMax / ntloop # Timesteps in s
xMax = 0.05 # Thickness in m 
nx = 20 #Number of spatial steps

# Vector to store final inside temperature for all methods
uf = np.zeros(len(ntloop))  # forward
ud = np.zeros(len(ntloop))  # dufort
ub = np.zeros(len(ntloop))  # backward
uc = np.zeros(len(ntloop))  # crank

# For each number of timesteps and each method, run simulation
for i, nt in enumerate(ntloop):
    
    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'forward', tempData)
    uf[i] = u[-1, -1]

    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'dufort', tempData)
    ud[i] = u[-1, -1]

    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'backward', tempData)
    ub[i] = u[-1, -1]

    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'crank', tempData)
    uc[i] = u[-1, -1]

# Plot temperature vs timestep
plt.figure()
plt.plot(dt, uf, label="Forward")
plt.xlabel("Timestep (s)")
plt.ylabel("Inner surface temperature (°C)")
plt.title("Forward Differencing Stability")
plt.grid()
plt.legend()
plt.show()


# stable methods comparison
plt.figure()
plt.plot(dt, ud, label="DuFort-Frankel")
plt.plot(dt, ub, label="Backward")
plt.plot(dt, uc, label="Crank-Nicolson")

plt.xlabel("Timestep (s)")
plt.ylabel("Inner surface temperature (°C)")
plt.title("Stable Methods Comparison")

# zoom in for clarity
plt.ylim(60, 62)

plt.legend()
plt.grid()
plt.show()

#plt.plot(tempData[:,0], tempData[:,1])
#plt.show()
