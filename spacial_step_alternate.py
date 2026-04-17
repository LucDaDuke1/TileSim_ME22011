# -*- coding: utf-8 -*-
"""
Created on Fri Apr  3 18:17:37 2026

@author: samue
"""

import matplotlib.pyplot as plt 
import numpy as np
import time
from calctemp import calctemp

tempData = np.load('temp597.npy') # Load boundary condition data
nxloop = np.arange(5, 300, 2) 
tMax = 4000 # Maximum time in s
xMax = 0.05 # Thickness in m 
nt = 2000 # Number of time steps
dx = xMax / nxloop

# Vector to store final inside temperature for all methods
uf = np.zeros(len(nxloop))  # forward
ufd = np.zeros(len(nxloop)) # forward difference
ud = np.zeros(len(nxloop))  # dufort
udd = np.zeros(len(nxloop)) # dufort difference
ub = np.zeros(len(nxloop))  # backward
ubd = np.zeros(len(nxloop)) # backward difference   
uc = np.zeros(len(nxloop))  # crank
ucd = np.zeros(len(nxloop)) # crank difference

# Vector to store computation time for each nx
times = np.zeros(len(nxloop))

# For each number of timesteps and each method, run simulation
for i, nx in enumerate(nxloop):
    start_time = time.time()
    
    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'forward', tempData)
    uf[i] = u[-1, -1]
    ufd[i] = uf[i] - uf[i-1]

    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'dufort', tempData)
    ud[i] = u[-1, -1]
    udd[i] = ud[i] - ud[i-1]

    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'backward', tempData)
    ub[i] = u[-1, -1]
    ubd[i] = ub[i] - ub[i-1]

    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'crank', tempData)
    uc[i] = u[-1, -1]
    ucd[i] = uc[i] - uc[i-1]
    
    end_time = time.time()
    times[i] = end_time - start_time

    print("Completed " + str(i+1) + "/" + str(len(nxloop)) + " with nx = " + str(nx))


ucd[0], udd[0], ubd[0], ufd[0] = np.nan, np.nan, np.nan, np.nan  # Set first values to NaN to avoid plotting them   


# Plot temperature vs timestep
plt.figure()
plt.plot(dx, ufd, label="Forward")
plt.xlabel("Spatial Step Size (m)")
plt.ylabel("Change in Inner surface temperature (accross number of steps) (°C)")
plt.title("Forward Differencing Instability")
plt.grid()
plt.legend()
plt.show()


# stable methods comparison
plt.figure()
plt.plot(dx, udd, label="DuFort-Frankel")
plt.plot(dx, ubd, label="Backward")
plt.plot(dx, ucd, label="Crank-Nicolson")
plt.xlabel("Spatial Step Size (m)")
plt.ylabel("Change in Inner surface temperature (accross number of steps) (°C)")
plt.title("Stable Methods Comparison")
plt.legend()
plt.grid()
plt.show()

# Plot computation time vs nx
plt.figure()
plt.plot(dx, times)
plt.xlabel("Spatial step (m))")
plt.ylabel("Computation time (s)")
plt.title("Computation Time vs Spatial Resolution")
plt.grid()
plt.show()