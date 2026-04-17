# -*- coding: utf-8 -*-
"""
Script to plot image of measured temperature, and trace it using the mouse.

Image from http://www.cs.odu.edu/~mln/ltrs-pdfs/NASA-aiaa-2001-0352.pdf
or https://pdfs.semanticscholar.org%2F4015%2F416b29f262013a20a9b515784cff30f84940.pdf

Template code created by N Johnston on 2025-02-23
Completed by L Yassin on 2026-03-29

"""
import matplotlib.pyplot as plt
import numpy as np

# Load and plot image
name = "temp597"
img = plt.imread(name + ".jpg")
plt.figure(3)
plt.imshow(img)

print("Click on the origin and ends of the axes")
# Get coordinates of three mouse clicks. You will need these to scale the data.
ax = plt.ginput(3)

# First one is the origin: get x and y coordinates
x0 = ax[0][0]
y0 = ax[0][1]

xscale = 2000 / (ax[1][0] - x0)
yscale = 2000 / (ax[2][1] - y0)


print("Click left mouse button on several points to trace the data. \n" + \
      "Click right mouse button to delete a point. \n " + \
      "Click middle mouse button or enter to end.")
# Get up to 10000 points
tempData = np.array(plt.ginput(10000))
# first column is time. convert from pixels to s. You need to figure out the scaling factor.
tempData[:,0] = (tempData[:,0] - x0) * xscale
# second column is temperature. Convert to F
tempData[:,1] = (tempData[:,1] - y0) * yscale
tempData[:,1] = (tempData[:,1] - 32) * 5/9


## beyond 2000s spacecraft is assumed to have landed ##
## therefore temp approaches ambient temp of 20 degrees, using a tanh function for smooth transition ##
start_t, start_u = tempData[-1]
target_u = 20

t_step = (4000 - start_t) / 49 # initial has 51 intervals
t_new = np.linspace(start_t, 4000, 49)
u_new = start_u - (start_u - target_u) * np.tanh(0.005*(t_new-start_t))

new = np.column_stack((t_new, u_new))
tempData = np.vstack((tempData, new))

#Plot the mapped data
plt.figure(4)
plt.plot(tempData[:,0], tempData[:,1])
plt.axis([0, 2000, 0, 1000])
plt.xlabel('Time (s)')
plt.ylabel('Temperature (deg C)')
plt.show()

# Save data to file
np.save(name, tempData)
print("Data saved to " + name + ".npy")
