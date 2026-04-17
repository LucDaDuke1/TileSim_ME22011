import matplotlib.pyplot as plt 
import numpy as np
from calctemp import calctemp

tempData = np.load('temp597.npy') # Load boundary condition data
ntloop = np.arange(40, 100000, 100) # nt = [40, 60, 80, ... , 1000]
tMax = 4000 # Maximum time in s
dt = tMax / ntloop # Timesteps in s
xMax = 0.05 # Thickness in m 
nx = 20 #Number of spatial steps

# Vector to store final inside temperature
ur = np.zeros(len(ntloop))  # crank
ud = np.zeros(len(ntloop)) # crank difference

# For each number of timesteps and each method, run simulation
for i, nt in enumerate(ntloop):
    (x, t, u) = calctemp(tMax, nt, xMax, nx, 'crank', tempData)
    ur[i] = u[-1, -1]
    ud[i] = ur[i] - ur[i-1]

    print("Completed " + str(i+1) + "/" + str(len(ntloop)) + " with nt = " + str(nt))

ud[0] = np.nan  # Set first value to NaN to avoid plotting it

# stable methods comparison
plt.figure()
plt.plot(dt, ud, label="Crank-Nicolson")

plt.xlabel("Timestep (s)")
plt.ylabel("Inner surface temperature (°C)")
plt.title("Stable Methods Comparison")


plt.legend()
plt.grid()
plt.show()

#plt.plot(tempData[:,0], tempData[:,1])
#plt.show()