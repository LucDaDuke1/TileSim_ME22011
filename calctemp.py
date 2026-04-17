import numpy as np
from tdm import tdm
import matplotlib as plt
import matplotlib.cm as cm

def calctemp(tMax, nt, xMax, nx, method, tempData,
             thermCon=0.10, density=1800, specHeat=710):
    """
    Function for modelling temperature in a spacecraft thermal protection tile
    Template code written by N Johnston, 2025-02-23
    Completed by S WHitton, L Yassin 2026/03 - 2026/04

    Parameters
    ----------
    tMax : float
        Maximum time for simulation (s).
    nt : int
        Number of time steps.
    xMax : float
        Thickness of tile (m).
    nx : int
        Number of spatial steps.
    method : string
        Name of numerical method.
    tempData : array
        Boundary condition data: column 1 - time (s); column 2 - temperature (C)

        
    Returns
    -------
    x : float array
        grid locations (m).
    t : float array
        time steps (s).
    u : float array
        computed temperatures (C).

    """

    # define arrays in x and t
    dx = xMax / nx
    x = dx * np.array(range(0, nx+1)) # 0 to nx

    dt = tMax / nt
    t = dt * np.array(range(0, nt+1)) # 0 to nt

    # initialise results matrix
    u = np.zeros((nt+1, nx+1))
    
    # interpolate data for outer boundary condition to get values at the timesteps
    outsideTemp = np.interp(t, tempData[:,0], tempData[:,1])

    # set material properties
    # Obtained from NASA document: Structures and Materials: Space Shuttle Tiles, Grades 5-8 - NASA
    # https://www.nasa.gov/wp-content/uploads/2023/06/shuttle-tiles-5-8v2.pdf
    # currently assuming constant properties throughout width
    alpha = thermCon/(density*specHeat)
    # initial conditions = initial outside temperature
    u[0, :] = outsideTemp[0]
    # mesh fourier number
    p = alpha * dt / dx ** 2
    
    if method == "forward":
        # insulated inside boundary set up
        i = np.arange(1, nx+1)
        ip = i + 1
        ip[nx-1] = nx - 1 
        im = i - 1
        
        # Outside boundary initial condition
        u[:, 0] = outsideTemp
        
        for n in range(nt):
            u[n + 1, i] = ((1 - 2 * p) * u[n, i] +
            p * (u[n, im] + u[n, ip])) # insulated neumann inside
            
    elif method == "dufort":
        # outside boundary condition
        u[:, 0] = outsideTemp
        # insulated inside boundary set up
        i = np.arange(1, nx+1)
        ip = i + 1
        ip[nx-1] = nx - 1 
        im = i - 1
        
        # use fd for start up n = 0
        u[1, i] = (1 - 2 * p) * u[0, i] + p * (u[0, im] + u[0, ip])
        
        for n in range(1, nt):
            u[n+1, i] = ((1 - 2 * p) * u[n-1, i] + 2 * p * (u[n, im] + u[n, ip])) / (1 + 2 * p)
                
    elif method == "backward":
        # Outside boundary condition
        u[:, 0] = outsideTemp

        for n in range(nt):
            # full system with a no-flow boundary at the RHS and dirichlet LHS
            a = -p * np.ones(nx+1)
            a[-1] = -2 * p
            
            b = (1 + 2 * p) * np.ones(nx+1)
            b[0] = 1
            
            c = -p * np.ones(nx+1)
            c[0] = 0
            c[-1] = 0
            
            d = u[n, :].copy()
            d[0] = u[n+1, 0]

            u[n+1,:] = tdm(a, b, c, d)

        
    elif method == "crank":
        # Outside boundary condition
        u[:, 0] = outsideTemp

        for n in range(nt):
            # Crank-Nicolson with a no-flow boundary at the RHS
            a = -p / 2 * np.ones(nx+1)
            a[-1] = -p
            
            b = (1 + p) * np.ones(nx+1)
            b[0] = 1
            
            c = -p / 2 * np.ones(nx+1)
            c[0] = 0

            d = np.zeros(nx+1)
            d[0] = u[n+1, 0]
            d[1:nx] = (
                (p / 2) * u[n, 0:nx-1]
                + (1 - p) * u[n, 1:nx]
                + (p / 2) * u[n, 2:nx+1]
            )

            d[nx] = p*u[n,nx-1] + (1-p)*u[n, nx]

            u[n+1, :] = tdm(a, b, c, d)
        
    else:
         print ("Error: undefined method")   
        

    return (x, t, u)
