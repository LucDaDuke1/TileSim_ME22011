# -*- coding: utf-8 -*-
"""
Created on Fri Apr  3 18:17:37 2026

@author: samue
"""

import matplotlib.pyplot as plt 
import numpy as np
from calctemp import calctemp

tempData = np.load('temp597.npy') # Load boundary condition data
nxloop = np.arange(5, 100, 2) 
tMax = 4000 # Maximum time in s
xMax = 0.05 # Thickness in m 
nt = 2000 # Number of time steps
dx = xMax / nxloop

# Vector to store final inside temperature for all methods
uf = np.zeros(len(nxloop))  # forward
ud = np.zeros(len(nxloop))  # dufort
ub = np.zeros(len(nxloop))  # backward
uc = np.zeros(len(nxloop))  # crank

# For each number of timesteps and each method, run simulation
for i, nx in enumerate(nxloop):
    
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
plt.plot(dx, uf, label="Forward")
plt.xlabel("Timestep (s)")
plt.ylabel("Inner surface temperature (°C)")
plt.title("Forward Differencing Stability")
plt.grid()
plt.legend()
plt.show()


# stable methods comparison
plt.figure()
plt.plot(dx, ud, label="DuFort-Frankel")
plt.plot(dx, ub, label="Backward")
plt.plot(dx, uc, label="Crank-Nicolson")
plt.xlabel("spacial step (m)")
plt.ylabel("Inner surface temperature (°C)")
plt.title("Stable Methods Comparison")
plt.legend()
plt.grid()
plt.show()