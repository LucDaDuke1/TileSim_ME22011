# -*- coding: utf-8 -*-
"""
Created on Wed Apr  8 19:55:02 2026

@author: samuel
"""

import matplotlib.pyplot as plt
import numpy as np
import matplotlib.cm as cm
from scipy.ndimage import gaussian_filter1d

def damage_prof_gen(severity_perc, frequency_perc, smooth_cof, ny):
    """
    Function for generating a randomised damage profile for 2D representation of
    heat protection tile.
    Code written by S Whitton, 2025-04-09

    Parameters
    ----------
    severity_perc : int
        percentage of maximum analytically derived damage is experienced (1-100).
    frequency_perc : int
        percentage of tile affected by intial damage spots (1-100).
    smooth_cof : int
        degree of smoothening applied after initial damage assignment, ie width of cracks etc.
    ny : int
        number of spacial steps in the y direction.

    Returns
    -------
    damage_prof : array
        array of values (0-1) corresponding to each ny node representing the level of damage experienced.

    """
    sev = severity_perc/100
    freq = frequency_perc / 100
    damage_prof = np.zeros(ny+1) # initialise profile 
    
    for j in range(ny+1):
        # randomly assigned damage model to only select y values 
        # at a frequency determined by input
        if np.random.rand() < freq : 
            # selected points recieve a random damage value with max determined by input severity
            damage_prof[j] = np.random.rand() * sev
    # smooth out the values to model cracks, heat damage radiation and overall realism etc
    # gaussian smoothing test
    profile = gaussian_filter1d(damage_prof, sigma=smooth_cof)
    
    return profile

def sor2d(tMax, nt, xMax, yMax, nx, ny, tempData, k = 0.1, rho = 1800, SpHe = 710,
          severity_perc =0.0 , frequency_perc =0.0, smooth_cof=2):
    """
    Function for modelling temperature in a spacecraft thermal protection tile in 2d using SOR.
    Code written by S Whitton, 2025-04-07

    Parameters
    ----------
    tMax : float
        Maximum time for simulation (s).
    nt : int
        Number of time steps.
    xMax : float
        Thickness of tile (m).
    yMax : float
        Width of tile (m)
    nx : int
        Number of spatial steps through the tile thickness.
    tempData : array
        Boundary condition data: column 1 - time (s); column 2 - temperature (C)

    Returns
    -------
    x : float array
        grid locations (m) x axis - thickness
    y : float array
        grid locations (m) y axis - width
    t : float array
        time steps (s).
    u : float array
        Computed temperatures (C).
    """
    
    # define arrays for time and space
    dx = xMax/nx
    x = dx * np.arange(0, nx+1) # 0-nx
    dy = yMax/ny
    y = dy * np.arange(0, ny+1) # 0-nx
    dt = tMax/nt
    t = dt * np.array(range(nt+1)) # 0-nt


    # determine material proeprties and damage values
    profile = damage_prof_gen(severity_perc, frequency_perc, smooth_cof, ny)
    
    k_dam = k + (7*k)*profile
    rho_dam = rho - (rho/2.5)*profile
    SpHe_dam = SpHe - (SpHe*225/710)*profile

    alpha_dam = k_dam / (rho_dam * SpHe_dam)
              
    # variable step size in x and y for computation speed requires differnt p vals
    p_y_dam = alpha_dam * dt / dy **2
    p_x_dam = alpha_dam * dt / dx ** 2
    
    outsideTemp = np.interp(t, tempData[:,0], tempData[:,1])
    
    # initialise results matrix
    u = np.zeros((nt+1, ny+1, nx+1))
    
    # initial conditions - same for all y vals
    u[0, :, :] = outsideTemp[0]
    # boundary conditions
    u[:, :, 0] = outsideTemp[:, None] # north boundary dirichlet 

    # setup for SOR implimentation
    maxIterations = 100 # increase for further accuracy - increased computation time
    tolerance = 1.e-6
    w=1 # initial w before optimisation in loop
              
    for n in range(nt):
        # initial guess values applied at start of timestep
        u[n + 1, :, :] = u[n, :, :]
        
        # iteration loop
        for iteration in range(maxIterations):
            change = 0 # initialise change
            for i in range(1,nx):
                
                for j in range(1,ny):
                    # vary p at each y step due to damage val
                    p_y = p_y_dam[j]
                    p_x = p_x_dam[j]
                    u_old = u[n+1, j, i]
                    
                    # internal points using CN matrix
                    u_new = ((u[n, j, i] * (1-p_x-p_y)) + \
                        (p_y/2) * (u[n, j-1, i] + u[n, j+1, i] + \
                        u[n+1, j-1, i] + u[n+1, j+1, i]) + \
                        (p_x/2) * (u[n, j, i-1] + u[n, j, i+1] + \
                        u[n+1, j, i-1] + u[n+1, j, i+1])) \
                        / (1 + p_x + p_y)
                        
                    # enforce boundary conditions
                    u[n+1, :, 0] = outsideTemp[n+1]
                    u[n+1, :, nx] = u[n+1, :, nx-1]
                    u[n+1, 0, :]  = u[n+1, 1, :]
                    u[n+1, ny, :] = u[n+1, ny-1, :]

                    # calculate new change 
                    delta_u = u_new - u_old
                    u[n + 1, j, i] += w * delta_u
                    change += abs(delta_u)
                
            # w optimisation for SOR
            change /= ((nx-1)*(ny-1))
            if iteration == nx + ny - 1:
                 oldChange = change
            elif iteration == nx + ny:
                 # Set estimated optimum relaxation factor
                 w = 2/(1+np.sqrt(1-change/oldChange))
    
            # check for convergence
            if change < tolerance:
                break
            
    return (x, y, t, u)
