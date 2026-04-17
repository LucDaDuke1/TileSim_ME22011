Welcome! 

TileSim is a joint project undertaken by Luc Yassin, Sam Whitton, and Hugh Wilson, for the ME22011 Engineering Computation semester 2 coureswork.

Most files can be run with just NumPy, SciPy, and Matplotlib. Where further modules are required, these have been listed next to the description.

Files included;


Primary file;

- TileSim.exe - GUI packaged as an exe to improve usability.
Note the source code can be accessed and run from gui/gui.py should this be preferred
If using the .py file instead: ADDITIONAL MODULES - customtkinter, tkinter, and PIL (Pillow)


Source code functions, analysis tools etc;

- auto_scan.py - This is the source code that automatically scans graphs, as per the extension task. ADDITIONAL MODULE - PIL (Pillow)
- calctemp.py - Primary 1D solver, contains function so must be run from elsewhere
- main.py - Simple platform to test and run calctemp or sor2d from
- plottemp.py - legacy boundary data generator, left in for completeness
- sor2d_damaged.py - 2D solver which utelises SOR algorithm, and has a damage function
- sor2d_damaged_gui.py - as above, but without the plotting functions for use in gui script
- spacial_step.py and spacial_step_alternate.py - very similar tools for analysing solver performance with regards to spacial steps
- stability_check.py - testing function to compare model stabilities across solver algorithm types
- tdm.py - matrix solver used for the Backward and Crank-Nichols methods
- thick_opt.py - search algorithm which outputs optimal thickness to achieve a user input max internal temp
- tile_thickness_heat_damage.py - analysis tool to demonstrate damaged tile performance
- time_step.py - analysis tool for performance of models across various time steps


Supplementary files;

- Images in b_img, these have been left in to demonstrate auto_scan.py
- Data in b_data, this is the auto_scan.py output, and the GUI and main.py both use these
- Fonts in /gui/fonts, these are opensource fonts used by the GUI.
- rocket_img.png in gui, this is a diagram used for tile selection
