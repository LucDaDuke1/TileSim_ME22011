import numpy as np

def tdm(a,b,c,d):
    # This solves a tri-diagonal matrix equation of the following form, to find u.

    #
    # (b[0]   c[0]   0      0      .      0     ) (u[0]  )   (d[0]  )
    # (a[1]   b[1]   c[1]   0      .      0     ) (u[1]  )   (d[1]  )
    # (0      a[2]   b[2]   c[2]   .      0     ).(u[2]  ) = (d[2]  ) 
    # (.      .      .      .      .      .     ) (.     )   (.     )
    # (0      0      .      a[n-2] b[n-2] c[n-2]) (u[n-2])   (d[n-2])  
    # (0      0      .      0      a[n-1] b[n-1]) (u[n-1])   (d[n-1])
    #
    # a, b, c and d are vectors defined as numpy arrays. 
    # Note that a[0] is not used.
    
    # Find number of rows/columns
    n = len(d) # Could use a or b instead
    
    # Create results vector
    u = np.zeros(n)
    

    # Eliminate a terms from rows 1 to n-1 and compute modfied b and d terms
    l = np.zeros(n) # l is a temp vector used in algo
    for i in range(1, n):
        l[i] = a[i] / b[i-1]
        b[i] = b[i] - l[i] * c[i-1]
        d[i] = d[i] - l[i] * d[i-1]
 
    # Now you can simply calculate u[n-1], as a[n-1] has been eliminated.
    u[n-1] = d[n-1] / b[n-1]
    
    # Loop backwards to find other u values by back-substitution
    for i in range(n-2, -1, -1):
        u[i] = (d[i] - c[i] * u[i+1]) / b[i]
        
    # And you're done.
    return u


