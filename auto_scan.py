import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
from scipy.signal import butter, sosfiltfilt

## -- INITIAL SPLIT AXIS AND RED LINE -- ##

target_u = 20

name = input("Enter the name of the image (without .png): ")
fullname = name + ".png"
fullname = 'b_img/' + fullname

img = np.asarray(Image.open(fullname))
#img = 255 - img # invert colors
img = img.astype(float) / 255 # convert to range [0,1]
#img = np.where(img >= 0.7, 1, 0) # convert to bmap

# separate colours
red = img[:,:,0]
green = img[:,:,1]
blue = img[:,:,2]

# cont is the difference between red and green+blue. It should be 1 for the red line, 1 > x > 0 for the axis and black writing
cont = red - green - blue
line = np.where(cont >= 0.7, 0, 1)
plt.imshow(line, cmap='gray')
plt.show()

comb = red + green + blue
axis = np.where(comb <= 0.2, 0, 1) # 0.8 is used instead of 1 to allow for noise in the red line
plt.imshow(axis, cmap='gray')
plt.show()


## -- FIND AXIS LOCATIONS -- ##


# look for x axis
# find row with most 0s, this should be the x axis  
i, j = axis.shape
count = np.zeros(i)
for i in range(i):
    for j in range(j):
        if axis[i,j] == 0:
            count[i] += 1

x_loc = np.where(count == np.max(count))[0][0]
print("x axis is at row " + str(x_loc))

# repeat for y axis
# just swap i and j
j, i = axis.shape
count = np.zeros(i)
for i in range(i):
    for j in range(j):
        if axis[j,i] == 0:
            count[i] += 1

y_loc = np.where(count == np.max(count))[0][0]
print("y axis is at column " + str(y_loc))

#plt.imshow(axis, cmap='gray')
#plt.show()


## -- FIND AXIS LENGTHS -- ##


x_axis = axis[x_loc,:]
y_axis = axis[:,y_loc]

# remove white space at front and rear
idx = []
for i in range(len(x_axis)):
    if x_axis[i] == 0:
        idx.append(i)

# will be more complex for y axis due to writing above and below
idy = []
for i in range(len(y_axis)):
    if y_axis[i] != y_axis[i-1]:
        idy.append(i)


x_axis = x_axis[idx[0]:idx[-1]+1]
y_axis = y_axis[idy[0]:idy[1]] # remove writing below

x_length = len(x_axis)
y_length = len(y_axis)

## -- TURN THE LINE INTO A 1D ARRAY -- ##


# trim the sides of the line bmap also, so it is consistent with the axis
line = line[idy[0]:idy[1], idx[0]:idx[-1]+1]
# plt.imshow(line, cmap='gray')
# plt.show()

# locate all of the red spots on each y line, to be averaged later to find the line location
id = np.empty(x_length)
id_temp = np.empty(x_length, dtype=object) # create empty array of lists
for i in range(x_length):
    id_temp[i] = []
    for j in range(y_length ):
        if line[j, i] != line[j-1, i]:
            id_temp[i].append(j)
    
    # turn initials into nans - to be handled later else average
    if id_temp[i] == []:
        id[i] = np.nan
    else:
        id[i] = np.mean(id_temp[i]) # average stored


# flipped, I think something to do with image datatype
id = y_length-id

# fix scaling to convert from pixels to F and then C
yscale = 2000 / (y_length)
temp = id * yscale
temp = (temp - 32) * 5/9
temp = np.nan_to_num(temp, nan=target_u) # replace nans with target_u, which is the ambient temperature
temp = temp[0:len(temp)-1] # remove last point


# make time array, using x length to find scaling factor
time = np.arange(0, x_length) * (2000 / x_length)
time = time[0:len(time)-1]


##  -- TENDS TOWARDS 20 DEGREES -- ##


t_step = (4000 - time[-1]) / len(time)
t_new = np.linspace(time[-1], 4000, len(time))
u_new = temp[-1] - (temp[-1] - target_u) * np.tanh(0.0001*(t_new-time[-1]))

time = np.concatenate((time, t_new))
temp = np.concatenate((temp, u_new))

# filter to remove noise, using a low pass Butterworth filter
nyq = 0.5 * 2000/x_length
cutoff = 1 / nyq  
sos = butter(5, cutoff, btype='low', analog=False, output='sos') 
temp = sosfiltfilt(sos, temp)

# finish off data read with time axis

tempData = np.column_stack((time, temp))

np.save('b_data/' + name, tempData)
print("Data saved to " + name + ".npy")

plt.plot(tempData[:,0], tempData[:,1])
plt.axis([0, 4000, 0, 1000])
plt.xlabel('Time (s)')
plt.ylabel('Temperature (deg C)')
plt.show()