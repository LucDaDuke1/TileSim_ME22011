import matplotlib.pyplot as plt
import matplotlib.cm as cm 
import numpy as np
from calctemp import calctemp
from sor2d_damaged import sor2d

# tempData: 1st column: time in s
# 2nd column: temperature in deg C
tile = input("Enter the name of the tile (default 597): ") or "597"
tempData = np.load('b_data/' + tile + '.npy')

(x, t, u) = calctemp(4000, 2000, 0.05, 50, 'crank', tempData)
sor2d(4000, 2000, 0.05, 0.25, 20, 20, tempData, 50.0 , 50.0, 2)

# 3D plot
fig, ax = plt.subplots(subplot_kw={"projection": "3d"})
xg, tg = np.meshgrid(x, t)
ax.plot_surface(tg, xg, u, cmap = cm.rainbow)
ax.set_xlabel('t (s)')
ax.set_ylabel('x (m)')
ax.set_zlabel('u (°C)')
plt.show()