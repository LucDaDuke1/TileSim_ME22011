from pathlib import Path
import sys
import threading
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import numpy as np
import matplotlib.cm as cm
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

PROJECT_ROOT = Path(__file__).resolve().parent.parent # bug fix to make sure base modules always accessible
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from calctemp import calctemp
from sor2d_damaged_gui import sor2d

# load fonts relative to this file so it works from any working directory
FONT_DIR = Path(__file__).resolve().parent / "fonts"
FONT_FILES = [
    "Inter-Regular.ttf",
    "InterDisplay-Black.ttf",
    "Inter-ExtraLightItalic.ttf",
    "Inter-SemiBold.ttf",
]


for font_file in FONT_FILES:
    font_path = FONT_DIR / font_file
    ctk.FontManager.load_font(str(font_path))


# set theme
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

# create main window
main = ctk.CTk()
main.geometry("1280x720")
main.title("Shuttle Tile Thermal Simulation")

plot_canvas_widget = {"3d": None, "2d": None}
plot_animation_state = {"after_id": None}

# title and subtitle  - title loaded second to avoid text being overwritten by subtitle
sub_1 = ctk.CTkLabel(
    main,
    text="A Space Shuttle thermal tile simulation tool",
    font=ctk.CTkFont(family="Inter ExtraLight Italic", size=16),
).place(x=20, y=87)

title = ctk.CTkLabel(
    main,
    text="TileSim",
    font=ctk.CTkFont(family="Inter Display Black", size=70, underline=True),
).place(x=20, y=10)


## PARAMETERS ##


# helper function to limit entry input to numbers only
def num_only(new_value: str) -> bool:
    if new_value == "":
        return True

    try:
        float(new_value)
        return True
    except ValueError:
        return False

n_check = main.register(num_only)

# parameter section title
var_title = ctk.CTkLabel(
    main,
    text="Parameters",
    font=ctk.CTkFont(family="Inter SemiBold", size=25),
).place(x=20, y=130)

# dimension selection name
dim_title = ctk.CTkLabel(
    main,
    text="Dimensions",
    font=ctk.CTkFont(family="Inter Regular", size=14),
).place(x=40, y=175)

# dimension selection function
def dim_call(choice):
    clear_frame(param_frame)

    if choice == "1D":
        build_1d_fields()
    elif choice == "2D":
        build_2d_fields()

# set a default
def_dim = ctk.StringVar(value="1D")

# build the drop down
dim_box = ctk.CTkComboBox(
    main,
    values=["1D", "2D"],
    command=dim_call,
    variable=def_dim,
)
dim_box.place(x=40, y=205)

# clear when selection occurs
def clear_frame(frame):
    for widget in frame.winfo_children():
        widget.destroy()

# create frame which will be used for 1D and 2D params
param_frame = ctk.CTkFrame(main, fg_color="transparent")
param_frame.place(x=0, y=240)

# create a plot window for 1D 3D results
def show_plot_in_pane(x, t, u, tile_name):
    # cleanup routine with a few cases to cover various bugs I encountered with the plot overrunning itself or not clearing properly etc
    if plot_animation_state["after_id"] is not None:
        main.after_cancel(plot_animation_state["after_id"])
        plot_animation_state["after_id"] = None

    if plot_canvas_widget["3d"] is not None:
        plot_canvas_widget["3d"].get_tk_widget().destroy()

    if plot_placeholder.winfo_exists():
        plot_placeholder.pack_forget()

    # plot formatting
    figure = Figure(figsize=(6.6, 5.1), dpi=100)
    ax = figure.add_subplot(111, projection="3d")
    xg, tg = np.meshgrid(x, t)

    ax.plot_surface(tg, xg, u, cmap=cm.rainbow)
    ax.set_xlabel("Time (s)", labelpad=10)
    ax.set_ylabel("Depth (m)", labelpad=10)
    ax.set_zlabel("Temperature (C°)", labelpad=10)
    ax.view_init(elev=28, azim=-125)

    figure.tight_layout()

    # place
    canvas = FigureCanvasTkAgg(figure, master=plot_pane)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)
    plot_canvas_widget["3d"] = canvas

# as above but for the 2D 4D results
def show_gif_in_pane(x, y, t, u, tile_name):
    # cleanup routine with a few cases to cover various bugs I encountered with the plot overrunning itself or not clearing properly etc
    if plot_animation_state["after_id"] is not None:
        main.after_cancel(plot_animation_state["after_id"])
        plot_animation_state["after_id"] = None

    if plot_canvas_widget["3d"] is not None:
        plot_canvas_widget["3d"].get_tk_widget().destroy()
        plot_canvas_widget["3d"] = None

    if plot_placeholder.winfo_exists():
        plot_placeholder.pack_forget()

    # plot formatting
    figure = Figure(figsize=(6.6, 5.1), dpi=100)
    ax = figure.add_subplot(111, projection="3d")

    x_grid, y_grid = np.meshgrid(x, y)
    z_min = float(np.min(u))
    z_max = float(np.max(u))
    surface = [
        ax.plot_surface(
            x_grid,
            y_grid,
            u[0, :, :],
            cmap=cm.viridis,
            vmin=z_min,
            vmax=z_max,
        )
    ]

    ax.set_xlabel("Thickness x (m)")
    ax.set_ylabel("Width y (m)")
    ax.set_zlabel("Temperature (C°)")
    ax.set_zlim(z_min, z_max)
    ax.view_init(elev=28, azim=-125)
    ax.set_title(f"t = {t[0]:.1f} s")
    image = surface[0]
    figure.tight_layout()

    # place
    canvas = FigureCanvasTkAgg(figure, master=plot_pane)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)
    plot_canvas_widget["3d"] = canvas

    # dont update for every step (was super slow and laggy)
    frame_stride = max(1, len(t) // 80)
    frame_numbers = list(range(0, len(t), frame_stride))
    if frame_numbers[-1] != len(t) - 1:
        frame_numbers.append(len(t) - 1)

    frame_index = {"i": 0}

    # update plot for next frame and loop
    def update_frame():
        i = frame_index["i"]
        frame_number = frame_numbers[i]

        surface[0].remove()
        surface[0] = ax.plot_surface(
            x_grid,
            y_grid,
            u[frame_number, :, :],
            cmap=cm.viridis,
            vmin=z_min,
            vmax=z_max,
        )
        ax.set_title(f"t = {t[frame_number]:.1f} s")
        canvas.draw_idle()

        frame_index["i"] = (i + 1) % len(frame_numbers)
        plot_animation_state["after_id"] = main.after(100, update_frame)

    update_frame()


show_3d_gif = show_gif_in_pane


# plot to show max temperature at inner surface over time, comparing damaged and undamaged if damage enabled
def show_inner_temp_plot(t, inner_undamaged, inner_damaged):
    # cleanup routine with a few cases to cover various bugs I encountered with the plot overrunning itself or not clearing properly etc
    if plot_canvas_widget["2d"] is not None:
        plot_canvas_widget["2d"].get_tk_widget().destroy()

    if inner_plot_placeholder.winfo_exists():
        inner_plot_placeholder.pack_forget()

    # plot formatting
    figure = Figure(figsize=(3.0, 1.95), dpi=100)
    ax = figure.add_subplot(111)

    ax.plot(t, inner_undamaged, label="Undamaged", color="#1F6AA5", linewidth=2)
    if inner_damaged is not None:
        ax.plot(t, inner_damaged, label="Damaged", color="#D97706", linewidth=2)

    ax.axhline(175, linestyle="--", color="#B91C1C")
    ax.set_xlabel("Time (s)", fontsize=9)
    ax.set_ylabel("Temp (C°)", fontsize=9)
    ax.legend(fontsize=8, loc="best")
    figure.tight_layout()

    # place
    canvas = FigureCanvasTkAgg(figure, master=inner_plot_pane)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)
    plot_canvas_widget["2d"] = canvas

# parameters inputs are built from here
# starting with 1D
def build_1d_fields():

    # thickness label
    ctk.CTkLabel(
        param_frame,
        text="Tile Thickness (mm)",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", pady=(0, 0), padx=40)

    # row so checkbox and entry can be together
    row_1 = ctk.CTkFrame(param_frame, fg_color="transparent")
    row_1.pack(anchor="w", padx=10, pady=(0, 12))

    # set defaults
    thick_check_var = ctk.StringVar(value="off")
    def_thickness = ctk.StringVar(value="50")

    # set entry with validation to only allow numbers (helper is above)
    thickness_entry = ctk.CTkEntry(
        row_1,
        validate="key",
        validatecommand=(n_check, "%P"),
        textvariable=def_thickness,
    )

    # checkbox func to enable/disable entry with formatting to grey out entry box when disabled (and reset to default)
    def thick_checkbox():
        if thick_check_var.get() == "on":
            thickness_entry.configure(
                state="normal",
                fg_color="white",
                text_color="black",
                border_color="#979DA2",
            )
        else:
            def_thickness.set("50")
            thickness_entry.configure(
                state="disabled",
                fg_color="#E5E5E5",
                text_color="#7A7A7A",
                border_color="#C8C8C8",
            )

    # checkbox formatting and place
    ctk.CTkCheckBox(
        row_1,
        command=thick_checkbox,
        variable=thick_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 5))

    # place and call once to set initial state
    thickness_entry.pack(side="left")
    thick_checkbox()

    # damage label
    ctk.CTkLabel(
        param_frame,
        text="Damage (%)",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", pady=(0, 0), padx=40)

    # row so checkbox and entry can be together
    row_2 = ctk.CTkFrame(param_frame, fg_color="transparent")
    row_2.pack(anchor="w", padx=10, pady=(0, 4))

    # set defaults
    dam_check_var = ctk.StringVar(value="off")
    def_dam = ctk.IntVar(value=0)
    dam_value_text = ctk.StringVar(value="0 %")

    # slider readout update func
    def update_dam_display(value):
        dam_value_text.set(f"{int(value)} %")

    # damage function, have just made a linear relationship using alternate material properties
    def update_material_damage():
        global d_therm_con, d_density, d_spec_heat
        base_therm_con = float(material_vars["thermCon"].get() or material_specs["thermCon"]["default"]) # was getting errors, but default fallback seems rock solid so far
        base_density = float(material_vars["density"].get() or material_specs["density"]["default"])
        base_spec_heat = float(material_vars["specHeat"].get() or material_specs["specHeat"]["default"])

        d_therm_con = base_therm_con + (base_therm_con/50) * def_dam.get()  # taking 50 % damage to be quoted damage in brief
        d_density = base_density - (base_density/(18*50)) * def_dam.get()
        d_spec_heat = base_spec_heat - (base_spec_heat*30/(710*50)) * def_dam.get()


    # material state lives here so damage callbacks can update it directly
    # utilised a dictionary, mostly for practice, but also allows tidy calls and updates with damage later
    material_specs = {
        "thermCon": {"title": "Thermal Conductivity (W/m K)", "default": "0.10"},
        "density": {"title": "Density (kg/m^3)", "default": "1800"},
        "specHeat": {"title": "Specific Heat (J/kg K)", "default": "710"},
    }

    # set order for consistent display with damage values also
    material_order = ["thermCon", "density", "specHeat"]

    # read default entries 
    material_vars = {
        key: ctk.StringVar(value=material_specs[key]["default"])
        for key in material_order
    }

    # temp filler, will remove later
    # Should be removable but something is still dependant?
    damaged_value_vars = {
        key: ctk.StringVar(value="Damaged: --")
        for key in material_order
    }

    # declare these early (as bugfix, may be possible to tidy up later?)
    material_entries = {}
    damaged_value_labels = {}
    damaged_value_rows = {}

    # set damage property readouts with rounding
    def set_damaged_properties():
        damaged_value_vars["thermCon"].set(f"Damaged: {d_therm_con:.2f}")
        damaged_value_vars["density"].set(f"Damaged: {d_density:.0f}")
        damaged_value_vars["specHeat"].set(f"Damaged: {d_spec_heat:.1f}")

    # update
    main.set_damaged_properties = set_damaged_properties

    # legacy system lived here, still used to tie everything together
    def update_material_damage_text(*_args): # args thing as a bugfix
        update_material_damage()
        set_damaged_properties()

    # update label visibility
    def update_damage_visibility():
        show_damaged_values = dam_check_var.get() == "on"
        for damaged_value_label in damaged_value_labels.values():
            if show_damaged_values:
                damaged_value_label.pack(anchor="w")
            else:
                damaged_value_label.pack_forget()

    # damage slider
    dam_entry = ctk.CTkSlider(
        row_2,
        from_=0,
        to=100,
        variable=def_dam,
        command=lambda value: (update_dam_display(value), update_material_damage_text()),
        width=100,
    )

    # slider value readout
    dam_value_label = ctk.CTkLabel(
        row_2,
        textvariable=dam_value_text,
        font=ctk.CTkFont(family="Inter Regular", size=14),
        width=40,
    )

    # damage checkbox func with plenty of formatting and defaulting
    def dam_checkbox():
        if dam_check_var.get() == "on":
            def_dam.set(50)
            dam_entry.set(50)
            update_dam_display(50)
            dam_entry.configure(
                state="normal",
                fg_color="#D9D9D9",
                progress_color="#1F6AA5",
                button_color="#1F6AA5",
                button_hover_color="#144870",
            )
            dam_value_label.configure(text_color="black")
        else:
            def_dam.set(0)
            dam_entry.set(0)
            update_dam_display(0)
            dam_entry.configure(
                state="disabled",
                fg_color="#E5E5E5",
                progress_color="#C8C8C8",
                button_color="#C8C8C8",
                button_hover_color="#C8C8C8",
            )
            dam_value_label.configure(text_color="#7A7A7A")

        # call update funcs for damage and visibility
        update_material_damage_text()
        update_damage_visibility()

    # damage checkbox build and place
    ctk.CTkCheckBox(
        row_2,
        command=dam_checkbox,
        variable=dam_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 2))

    # damage slider and value place
    dam_entry.pack(side="left")
    dam_value_label.pack(side="left", padx=(8, 0))
    update_dam_display(def_dam.get()) # call once to set initial display

    # material parameters
    material_section = ctk.CTkFrame(param_frame, fg_color="transparent")
    material_section.pack(anchor="w", fill="x", pady=(4, 0))

    # title row so that toggle arrow is inline
    material_title_row = ctk.CTkFrame(material_section, fg_color="transparent")
    material_title_row.pack(anchor="w", padx=10, pady=(0, 0))

    # toggle arrow and checkbox defaults
    material_check_var = ctk.StringVar(value="off")
    material_visible = {"shown": False}

    # material checkbox func, formatting and defaulting
    def material_checkbox():
        is_enabled = material_check_var.get() == "on"
        entry_state = "normal" if is_enabled else "disabled"
        entry_fg = "white" if is_enabled else "#E5E5E5"
        entry_text = "black" if is_enabled else "#7A7A7A"
        entry_border = "#979DA2" if is_enabled else "#C8C8C8"

        # call dict defaults
        if not is_enabled:
            for key in material_order:
                material_vars[key].set(material_specs[key]["default"])

        # call above formatting in a loop
        for material_entry in material_entries.values():
            material_entry.configure(
                state=entry_state,
                fg_color=entry_fg,
                text_color=entry_text,
                border_color=entry_border,
            )

    # build and place material checkbox
    ctk.CTkCheckBox(
        material_title_row,
        command=material_checkbox,
        variable=material_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 6))

    # material properties title
    ctk.CTkLabel(
        material_title_row,
        text="Material Properties",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(side="left")

    # make a frame that will appear and dissappear according to toggle arrow state
    material_content = ctk.CTkFrame(material_section, fg_color="transparent")

    # build material entries with dictionary, uses loop for tidyness
    for key in material_order:
        # material titles
        ctk.CTkLabel(
            material_content,
            text=material_specs[key]["title"],
            font=ctk.CTkFont(family="Inter Regular", size=14),
        ).pack(anchor="w", padx=40, pady=(0, 2))

        # material entries
        material_entry = ctk.CTkEntry(
            material_content,
            validate="key",
            validatecommand=(n_check, "%P"),
            textvariable=material_vars[key],
        )

        # place
        material_entry.pack(anchor="w", padx=40, pady=(0, 0))
        material_entries[key] = material_entry

        # insert damaged value rows, default as transparent
        damaged_value_row = ctk.CTkFrame(material_content, fg_color="transparent", height=20)
        damaged_value_row.pack(anchor="w", padx=40, pady=(0, 0), fill="x")
        damaged_value_rows[key] = damaged_value_row

        # damaged value build 
        damaged_value_label = ctk.CTkLabel(
            damaged_value_row,
            textvariable=damaged_value_vars[key],
            font=ctk.CTkFont(size=12, slant="italic"),
            text_color="#5F5F5F",
            anchor="w",
            justify="left",
            padx=2,
        )
        
        # place
        damaged_value_label.pack(anchor="w")
        damaged_value_labels[key] = damaged_value_label

    # toggle menu arrow func and formatting
    def toggle_material_visibility():
        if material_visible["shown"]:
            material_content.pack_forget()
            material_toggle_button.configure(text="\u2bc8")
            material_visible["shown"] = False
        else:
            material_content.pack(anchor="w", pady=(0, 0))
            material_toggle_button.configure(text="\u2bc6")
            material_visible["shown"] = True

    # toggle button build and place
    material_toggle_button = ctk.CTkButton(
        material_title_row,
        text="\u2bc8",
        width=24,
        height=24,
        fg_color="transparent",
        hover_color=ctk.ThemeManager.theme["CTkFrame"]["fg_color"],
        text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color"],
        border_width=0,
        command=toggle_material_visibility,
    )
    material_toggle_button.pack(side="left", padx=(8, 0))

    # update funcs
    for material_var in material_vars.values():
        material_var.trace_add("write", update_material_damage_text)

    update_material_damage_text()
    dam_checkbox()
    material_checkbox()

    # solver foundation build
    solver_section = ctk.CTkFrame(param_frame, fg_color="transparent")
    solver_section.pack(anchor="w", fill="x", pady=(8, 0))

    solver_title_row = ctk.CTkFrame(solver_section, fg_color="transparent")
    solver_title_row.pack(anchor="w", padx=10, pady=(0, 0))

    # and of course, default setting
    solver_check_var = ctk.StringVar(value="off")
    solver_visible = {"shown": False}

    # dict again, i think ctk variables where a bugfix (attempt?)
    solver_settings = {
        "time_steps": ctk.StringVar(value="2000"),
        "space_steps": ctk.StringVar(value="50"),
        "solve_mode": ctk.StringVar(value="Crank Nicholson"),
    }
    solver_entries = {}

    # solver checkbox func with formatting and defaulting
    def solver_checkbox():
        is_enabled = solver_check_var.get() == "on"
        entry_state = "normal" if is_enabled else "disabled"
        entry_fg = "white" if is_enabled else "#E5E5E5"
        entry_text = "black" if is_enabled else "#7A7A7A"
        entry_border = "#979DA2" if is_enabled else "#C8C8C8"

        # defaults
        if not is_enabled:
            solver_settings["time_steps"].set("2000")
            solver_settings["space_steps"].set("50")
            solver_settings["solve_mode"].set("Crank Nicholson")

        # double loop for formatting
        for key, widget in solver_entries.items():
            if key == "solve_mode":
                widget.configure(
                    state=entry_state,
                    fg_color=entry_fg,
                    text_color=entry_text,
                    border_color=entry_border,
                    button_color=entry_border,
                    button_hover_color=entry_border,
                )
            else:
                widget.configure(
                    state=entry_state,
                    fg_color=entry_fg,
                    text_color=entry_text,
                    border_color=entry_border,
                )

    # build and place solver checkbox
    ctk.CTkCheckBox(
        solver_title_row,
        command=solver_checkbox,
        variable=solver_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 6))

    # solver settings title
    ctk.CTkLabel(
        solver_title_row,
        text="Solver Settings",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(side="left")

    # default invisible
    solver_content = ctk.CTkFrame(solver_section, fg_color="transparent")

    # solver entries are directly applied to the dict values, tried to use same approach for materials, but was unstable with damage interations
    # (solver settings section predates materials section)

    # time steps title and entry
    ctk.CTkLabel(
        solver_content,
        text="Number of Time Steps",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", padx=40, pady=(0, 2))
    solver_entries["time_steps"] = ctk.CTkEntry(
        solver_content,
        validate="key",
        validatecommand=(n_check, "%P"),
        textvariable=solver_settings["time_steps"],
    )
    solver_entries["time_steps"].pack(anchor="w", padx=40, pady=(0, 8))

    # space steps title and entry
    ctk.CTkLabel(
        solver_content,
        text="Number of Spatial Steps",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", padx=40, pady=(0, 2))
    solver_entries["space_steps"] = ctk.CTkEntry(
        solver_content,
        validate="key",
        validatecommand=(n_check, "%P"),
        textvariable=solver_settings["space_steps"],
    )
    solver_entries["space_steps"].pack(anchor="w", padx=40, pady=(0, 8))

    # solve mode title and dropdown menu
    ctk.CTkLabel(
        solver_content,
        text="Solve Mode",
        font=ctk.CTkFont(family="Inter Regular", size=13),
    ).pack(anchor="w", padx=40, pady=(0, 2))
    solver_entries["solve_mode"] = ctk.CTkComboBox(
        solver_content,
        values=["Forward", "DuFort-Frankel", "Backward", "Crank Nicholson"],
        variable=solver_settings["solve_mode"],
        state="readonly",
    )
    solver_entries["solve_mode"].pack(anchor="w", padx=40, pady=(0, 8))

    # toggle arrow func and formatting
    def toggle_solver_visibility():
        if solver_visible["shown"]:
            solver_content.pack_forget()
            solver_toggle_button.configure(text="\u2bc8")
            solver_visible["shown"] = False
        else:
            solver_content.pack(anchor="w", pady=(0, 0))
            solver_toggle_button.configure(text="\u2bc6")
            solver_visible["shown"] = True

    # toggle button build and place
    solver_toggle_button = ctk.CTkButton(
        solver_title_row,
        text="\u2bc8",
        width=24,
        height=24,
        fg_color="transparent",
        hover_color=ctk.ThemeManager.theme["CTkFrame"]["fg_color"],
        text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color"],
        border_width=0,
        command=toggle_solver_visibility,
    )
    solver_toggle_button.pack(side="left", padx=(8, 0))

    # update
    solver_checkbox()

    # change from 'frontend names' to 'backend names'
    method_map = {
        "Forward": "forward",
        "DuFort-Frankel": "dufort",
        "Backward": "backward",
        "Crank Nicholson": "crank",
    }

    # plot function, the money maker, the big cheese, the call to arms, the main event,
    def plot_3d_temperature():

        # default tile to 597 (the example one in the brief)
        selected_tile_name = selected_point["name"]
        if selected_tile_name is None:
            selected_tile_name = "597"  # default tile if none selected
            return

        # gather parameters for calculation
        thickness_mm = float(def_thickness.get())
        nt = int(float(solver_settings["time_steps"].get())) # had to do some weird float to int conversion to avoid tkinter string var issues, but seems stable enough
        nx = int(float(solver_settings["space_steps"].get()))

        base_therm_con = float(material_vars["thermCon"].get())
        base_density = float(material_vars["density"].get())
        base_spec_heat = float(material_vars["specHeat"].get())

        # use damaged material properties if damage enabled
        use_damaged_material = dam_check_var.get() == "on"
        if use_damaged_material:
            therm_con = d_therm_con
            density = d_density
            spec_heat = d_spec_heat
        else:
            therm_con = base_therm_con
            density = base_density
            spec_heat = base_spec_heat

        # find and translate method name
        method_name = solver_settings["solve_mode"].get()
        method = method_map.get(method_name)

        # data read
        data_path = PROJECT_ROOT / "b_data" / f"{selected_tile_name}.npy"
        temp_data = np.load(data_path)
        t_max = float(temp_data[-1, 0]) # coverall incase auto_scan adds an extra sec or two 
        x_max = thickness_mm / 1000.0

        # update
        main.update_idletasks()

        # call 1D func
        x, t, u = calctemp(
            t_max,
            nt,
            x_max,
            nx,
            method,
            temp_data,
            therm_con,
            density,
            spec_heat,
        )

        # export the dirty work to the plot function, which will handle all the formatting and placement etc
        show_plot_in_pane(x, t, u, selected_tile_name)

        # rinse and repeat for inner surface plot, with damaged material as well if enabled
        if use_damaged_material:
            _, _, u_undamaged = calctemp(
                t_max,
                nt,
                x_max,
                nx,
                method,
                temp_data,
                base_therm_con,
                base_density,
                base_spec_heat,
            )
        else:
            u_undamaged = u

        inner_undamaged = u_undamaged[:, -1]

        # make sure damaged is empty
        inner_damaged = None

        # as above, but for damaged material
        if use_damaged_material:
            _, _, u_damaged = calctemp(
                t_max,
                nt,
                x_max,
                nx,
                method,
                temp_data,
                d_therm_con,
                d_density,
                d_spec_heat,
            )
            inner_damaged = u_damaged[:, -1]

        # offload data upstairs for plotting
        show_inner_temp_plot(
            t,
            inner_undamaged,
            inner_damaged
        )

    # nice shiny button for plotting
    plot_button = ctk.CTkButton(
        param_frame,
        text="Plot",
        command=plot_3d_temperature,
        width=140,
    )
    plot_button.pack(anchor="w", padx=40, pady=(16, 4))

# most of this is Ctrl + C, Ctrl + V from above, some additions / cuts in accordance with the parameters of out 2D func
# unfortunatly that does not extend to commenting. Thanks past Luc :)
def build_2d_fields():
    
    # thickness
    ctk.CTkLabel(
        param_frame,
        text="Tile Thickness (mm)",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", pady=(0, 0), padx=40)

    # build row for checkbox and entry to live together
    row_1 = ctk.CTkFrame(param_frame, fg_color="transparent")
    row_1.pack(anchor="w", padx=10, pady=(0, 12))

    # defaults
    thick_check_var = ctk.StringVar(value="off")
    def_thickness = ctk.StringVar(value="50")

    # entry box (note validation)
    thickness_entry = ctk.CTkEntry(
        row_1,
        validate="key",
        validatecommand=(n_check, "%P"),
        textvariable=def_thickness,
    )

    # checkbox func to enable / disable entry with formatting to grey out entry box when disabled (and reset to default)
    def thick_checkbox():
        if thick_check_var.get() == "on":
            thickness_entry.configure(
                state="normal",
                fg_color="white",
                text_color="black",
                border_color="#979DA2",
            )
        else:
            def_thickness.set("50")
            thickness_entry.configure(
                state="disabled",
                fg_color="#E5E5E5",
                text_color="#7A7A7A",
                border_color="#C8C8C8",
            )

    # build and place checkbox with formatting
    ctk.CTkCheckBox(
        row_1,
        command=thick_checkbox,
        variable=thick_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 5))

    # place and call once to set initial state
    thickness_entry.pack(side="left")
    thick_checkbox()

    # identical to above, but for width
    ctk.CTkLabel(
        param_frame,
        text="Tile Width (mm)",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", pady=(0, 0), padx=40)

    # row so checkbox and entry can be together
    row_width = ctk.CTkFrame(param_frame, fg_color="transparent")
    row_width.pack(anchor="w", padx=10, pady=(0, 12))

    # defaults
    width_check_var = ctk.StringVar(value="off")
    def_width = ctk.StringVar(value="100")

    # build entry with validation
    width_entry = ctk.CTkEntry(
        row_width,
        validate="key",
        validatecommand=(n_check, "%P"),
        textvariable=def_width,
    )

    # width checkbox function with formatting and defaulting
    def width_checkbox():
        if width_check_var.get() == "on":
            width_entry.configure(
                state="normal",
                fg_color="white",
                text_color="black",
                border_color="#979DA2",
            )
        else:
            def_width.set("100")
            width_entry.configure(
                state="disabled",
                fg_color="#E5E5E5",
                text_color="#7A7A7A",
                border_color="#C8C8C8",
            )

    # checkbox build and place with formatting
    ctk.CTkCheckBox(
        row_width,
        command=width_checkbox,
        variable=width_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 5))

    # place and call once to set initial state
    width_entry.pack(side="left")
    width_checkbox()

    # damage settings
    # build frame for damage settings section, to allow for easy toggle and formatting
    damage_section = ctk.CTkFrame(param_frame, fg_color="transparent")
    damage_section.pack(anchor="w", fill="x", pady=(0, 4))

    # title row so that toggle arrow is inline with title and checkbox, also allows for easy formatting and placement
    damage_title_row = ctk.CTkFrame(damage_section, fg_color="transparent")
    damage_title_row.pack(anchor="w", padx=10, pady=(0, 0))

    # defaults 
    dam_check_var = ctk.StringVar(value="off")
    damage_visible = {"shown": False}
    def_dam = ctk.IntVar(value=0)
    dam_value_text = ctk.StringVar(value="0 %")
    damage_frequency_var = ctk.IntVar(value=50)
    damage_frequency_text = ctk.StringVar(value="50 %")

    # slider readout update funcs
    def update_dam_display(value):
        dam_value_text.set(f"{int(float(value))} %")

    def update_frequency_display(value):
        damage_frequency_text.set(f"{int(float(value))} %")

    # material state lives here so damage callbacks can update it directly
    # see 1D ver for more explanation, despite lower functionality requirements, was easier to maintain than to gut and start again
    material_specs = {
        "thermCon": {"title": "Thermal Conductivity (W/m K)", "default": "0.10"},
        "density": {"title": "Density (kg/m^3)", "default": "1800"},
        "specHeat": {"title": "Specific Heat (J/kg K)", "default": "710"},
    }
    material_order = ["thermCon", "density", "specHeat"]
    material_vars = {
        key: ctk.StringVar(value=material_specs[key]["default"])
        for key in material_order
    }
    material_entries = {}

    # 2D damage is offloaded into the sor2d function
    # as a result, need damage severity AND frequency, but can just pass these off
    # toggle menu used as a result

    # damage toggle build and place
    ctk.CTkCheckBox(
        damage_title_row,
        command=lambda: dam_checkbox(),
        variable=dam_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 6))

    # damage title
    ctk.CTkLabel(
        damage_title_row,
        text="Damage Settings",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(side="left")

    # default to invisible
    damage_content = ctk.CTkFrame(damage_section, fg_color="transparent")

    # damage severity title
    ctk.CTkLabel(
        damage_content,
        text="Damage Severity (%)",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", padx=40, pady=(0, 2))

    # damage severity slider and value need to be together, so put in a row frame
    row_2 = ctk.CTkFrame(damage_content, fg_color="transparent")
    row_2.pack(anchor="w", padx=40, pady=(0, 8))

    # damage severity slider build (note 1D damage ~ 2D damage severity, var names have been reused)
    dam_entry = ctk.CTkSlider(
        row_2,
        from_=0,
        to=100,
        variable=def_dam,
        command=lambda value: (update_dam_display(value)),
        width=100,
    )

    # slider readout
    dam_value_label = ctk.CTkLabel(
        row_2,
        textvariable=dam_value_text,
        font=ctk.CTkFont(family="Inter Regular", size=14),
        width=40,
    )

    # damage frequency title
    ctk.CTkLabel(
        damage_content,
        text="Damage Frequency (%)",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", padx=40, pady=(0, 2))

    # damage frequency slider and value also need to be together, so another row frame
    frequency_row = ctk.CTkFrame(damage_content, fg_color="transparent")
    frequency_row.pack(anchor="w", padx=40, pady=(0, 0))

    # damage frequency slider build
    damage_frequency_slider = ctk.CTkSlider(
        frequency_row,
        from_=0,
        to=100,
        variable=damage_frequency_var,
        command=lambda value: update_frequency_display(value),
        width=100,
    )

    # damage frequency slider readout
    damage_frequency_label = ctk.CTkLabel(
        frequency_row,
        textvariable=damage_frequency_text,
        font=ctk.CTkFont(family="Inter Regular", size=14),
        width=40,
    )

    # damage checkbox function with formatting, defaulting, and update func calls for damage and visibility
    # this is only longer than others because sliders have more parts to set the colours for (inc readout etc)
    def dam_checkbox():
        if dam_check_var.get() == "on":
            def_dam.set(50)
            dam_entry.set(50)
            update_dam_display(50)
            damage_frequency_var.set(50)
            damage_frequency_slider.set(50)
            update_frequency_display(50)
            dam_entry.configure(
                state="normal",
                fg_color="#D9D9D9",
                progress_color="#1F6AA5",
                button_color="#1F6AA5",
                button_hover_color="#144870",
            )
            dam_value_label.configure(text_color="black")
            damage_frequency_slider.configure(
                state="normal",
                fg_color="#D9D9D9",
                progress_color="#1F6AA5",
                button_color="#1F6AA5",
                button_hover_color="#144870",
            )
            damage_frequency_label.configure(text_color="black")
        else:
            def_dam.set(0)
            dam_entry.set(0)
            update_dam_display(0)
            damage_frequency_var.set(50)
            damage_frequency_slider.set(50)
            update_frequency_display(50)
            dam_entry.configure(
                state="disabled",
                fg_color="#E5E5E5",
                progress_color="#C8C8C8",
                button_color="#C8C8C8",
                button_hover_color="#C8C8C8",
            )
            dam_value_label.configure(text_color="#7A7A7A")
            damage_frequency_slider.configure(
                state="disabled",
                fg_color="#E5E5E5",
                progress_color="#C8C8C8",
                button_color="#C8C8C8",
                button_hover_color="#C8C8C8",
            )
            damage_frequency_label.configure(text_color="#7A7A7A")

    # build and place damage vars, call update funcs to init
    dam_entry.pack(side="left")
    dam_value_label.pack(side="left", padx=(8, 0))
    damage_frequency_slider.pack(side="left")
    damage_frequency_label.pack(side="left", padx=(8, 0))
    update_dam_display(def_dam.get())
    update_frequency_display(damage_frequency_var.get())

    # damage toggle menu func and formatting
    def toggle_damage_visibility():
        if damage_visible["shown"]:
            damage_content.pack_forget()
            damage_toggle_button.configure(text="\u2bc8")
            damage_visible["shown"] = False
        else:
            damage_content.pack(anchor="w", pady=(0, 0))
            damage_toggle_button.configure(text="\u2bc6")
            damage_visible["shown"] = True

    # damage toggle button build and place
    damage_toggle_button = ctk.CTkButton(
        damage_title_row,
        text="\u2bc8",
        width=24,
        height=24,
        fg_color="transparent",
        hover_color=ctk.ThemeManager.theme["CTkFrame"]["fg_color"],
        text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color"],
        border_width=0,
        command=toggle_damage_visibility,
    )
    damage_toggle_button.pack(side="left", padx=(8, 0))

    # material parameters
    # frame for easy hiding and formatting
    material_section = ctk.CTkFrame(param_frame, fg_color="transparent")
    material_section.pack(anchor="w", fill="x", pady=(4, 0))

    # title row for toggle menu alignment and formatting
    material_title_row = ctk.CTkFrame(material_section, fg_color="transparent")
    material_title_row.pack(anchor="w", padx=10, pady=(0, 0))

    # set defaults
    material_check_var = ctk.StringVar(value="off")
    material_visible = {"shown": False}

    # checkbox func, reseting and formatting
    def material_checkbox():
        is_enabled = material_check_var.get() == "on"
        entry_state = "normal" if is_enabled else "disabled"
        entry_fg = "white" if is_enabled else "#E5E5E5"
        entry_text = "black" if is_enabled else "#7A7A7A"
        entry_border = "#979DA2" if is_enabled else "#C8C8C8"

        if not is_enabled:
            for key in material_order:
                material_vars[key].set(material_specs[key]["default"])

        for material_entry in material_entries.values():
            material_entry.configure(
                state=entry_state,
                fg_color=entry_fg,
                text_color=entry_text,
                border_color=entry_border,
            )

    # build and place material checkbox with formatting
    ctk.CTkCheckBox(
        material_title_row,
        command=material_checkbox,
        variable=material_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 6))

    # material properties title
    ctk.CTkLabel(
        material_title_row,
        text="Material Properties",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(side="left")

    # default invisible
    material_content = ctk.CTkFrame(material_section, fg_color="transparent")

    # build and place loop
    for key in material_order:
        
        # build label
        ctk.CTkLabel(
            material_content,
            text=material_specs[key]["title"],
            font=ctk.CTkFont(family="Inter Regular", size=14),
        ).pack(anchor="w", padx=40, pady=(0, 2))

        # build entry
        material_entry = ctk.CTkEntry(
            material_content,
            validate="key",
            validatecommand=(n_check, "%P"),
            textvariable=material_vars[key],
        )
        
        # place and init entry store with defaults
        material_entry.pack(anchor="w", padx=40, pady=(0, 0))
        material_entries[key] = material_entry

    # toggle button formatting func
    def toggle_material_visibility():
        if material_visible["shown"]:
            material_content.pack_forget()
            material_toggle_button.configure(text="\u2bc8")
            material_visible["shown"] = False
        else:
            material_content.pack(anchor="w", pady=(0, 0))
            material_toggle_button.configure(text="\u2bc6")
            material_visible["shown"] = True

    # toggle button build and place
    material_toggle_button = ctk.CTkButton(
        material_title_row,
        text="\u2bc8",
        width=24,
        height=24,
        fg_color="transparent",
        hover_color=ctk.ThemeManager.theme["CTkFrame"]["fg_color"],
        text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color"],
        border_width=0,
        command=toggle_material_visibility,
    )
    material_toggle_button.pack(side="left", padx=(8, 0))

    # updates
    dam_checkbox()
    material_checkbox()

    # solver settings
    # frame for easy hiding and formatting
    solver_section = ctk.CTkFrame(param_frame, fg_color="transparent")
    solver_section.pack(anchor="w", fill="x", pady=(8, 0))

    # row for checkbox and toggle
    solver_title_row = ctk.CTkFrame(solver_section, fg_color="transparent")
    solver_title_row.pack(anchor="w", padx=10, pady=(0, 0))

    # defaults
    solver_check_var = ctk.StringVar(value="off")
    solver_visible = {"shown": False}

    # defaults part 2 electric boogaloo
    # again with the ctk vars, unfortunately I cannot remember if these are a bugfix solution or are legacy from somewhere
    solver_settings = {
        "time_steps": ctk.StringVar(value="2000"),
        "thickness_steps": ctk.StringVar(value="20"),
        "width_steps": ctk.StringVar(value="20"),
    }
    solver_entries = {}

    # solver checkbox func with formatting, defaulting, and entry dict update for easy access when toggling
    def solver_checkbox():
        is_enabled = solver_check_var.get() == "on"
        entry_state = "normal" if is_enabled else "disabled"
        entry_fg = "white" if is_enabled else "#E5E5E5"
        entry_text = "black" if is_enabled else "#7A7A7A"
        entry_border = "#979DA2" if is_enabled else "#C8C8C8"

        if not is_enabled:
            solver_settings["time_steps"].set("2000")
            solver_settings["thickness_steps"].set("20")
            solver_settings["width_steps"].set("20")

        for key, widget in solver_entries.items():
            if key == "solve_mode":
                widget.configure(
                    state=entry_state,
                    fg_color=entry_fg,
                    text_color=entry_text,
                    border_color=entry_border,
                    button_color=entry_border,
                    button_hover_color=entry_border,
                )
            else:
                widget.configure(
                    state=entry_state,
                    fg_color=entry_fg,
                    text_color=entry_text,
                    border_color=entry_border,
                )

    # build and place solver checkbox with formatting
    ctk.CTkCheckBox(
        solver_title_row,
        command=solver_checkbox,
        variable=solver_check_var,
        onvalue="on",
        offvalue="off",
        text="",
        width=10,
        checkbox_width=18,
        checkbox_height=18,
    ).pack(side="left", padx=(0, 6))

    # solver settings title
    ctk.CTkLabel(
        solver_title_row,
        text="Solver Settings",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(side="left")

    # default invisible
    solver_content = ctk.CTkFrame(solver_section, fg_color="transparent")

    # again, identical build to 1D, but without the solve mode dropmode, and with a step entry for both directions
    # time steps title and entry
    ctk.CTkLabel(
        solver_content,
        text="Number of Time Steps",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", padx=40, pady=(0, 2))
    solver_entries["time_steps"] = ctk.CTkEntry(
        solver_content,
        validate="key",
        validatecommand=(n_check, "%P"),
        textvariable=solver_settings["time_steps"],
    )
    solver_entries["time_steps"].pack(anchor="w", padx=40, pady=(0, 8))

    # thickness steps title and entry
    ctk.CTkLabel(
        solver_content,
        text="Number of Thickness Steps",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", padx=40, pady=(0, 2))
    solver_entries["thickness_steps"] = ctk.CTkEntry(
        solver_content,
        validate="key",
        validatecommand=(n_check, "%P"),
        textvariable=solver_settings["thickness_steps"],
    )
    solver_entries["thickness_steps"].pack(anchor="w", padx=40, pady=(0, 8))

    # width steps title and entry
    ctk.CTkLabel(
        solver_content,
        text="Number of Width Steps",
        font=ctk.CTkFont(family="Inter Regular", size=14),
    ).pack(anchor="w", padx=40, pady=(0, 2))
    solver_entries["width_steps"] = ctk.CTkEntry(
        solver_content,
        validate="key",
        validatecommand=(n_check, "%P"),
        textvariable=solver_settings["width_steps"],
    )
    solver_entries["width_steps"].pack(anchor="w", padx=40, pady=(0, 8))

    # toggle button func and formatting
    def toggle_solver_visibility():
        if solver_visible["shown"]:
            solver_content.pack_forget()
            solver_toggle_button.configure(text="\u2bc8")
            solver_visible["shown"] = False
        else:
            solver_content.pack(anchor="w", pady=(0, 0))
            solver_toggle_button.configure(text="\u2bc6")
            solver_visible["shown"] = True

    # solver toggle button build and place
    solver_toggle_button = ctk.CTkButton(
        solver_title_row,
        text="\u2bc8",
        width=24,
        height=24,
        fg_color="transparent",
        hover_color=ctk.ThemeManager.theme["CTkFrame"]["fg_color"],
        text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color"],
        border_width=0,
        command=toggle_solver_visibility,
    )
    solver_toggle_button.pack(side="left", padx=(8, 0))

    # update
    solver_checkbox()

    # the money maker's big brother. This is it. The coup de grace.
    def plot_3d_temperature():

        # default tile selection
        selected_tile_name = selected_point["name"]
        if selected_tile_name is None:
            selected_tile_name = "597"  # default tile if none selected
            return

        # gather parameters for calculation
        thickness_mm = float(def_thickness.get())
        width_mm = float(def_width.get())
        nt = int(float(solver_settings["time_steps"].get())) # had to do some weird float to int conversion to avoid tkinter string var issues, but seems stable enough
        nx = int(float(solver_settings["thickness_steps"].get()))
        ny = int(float(solver_settings["width_steps"].get()))

        # damage parameters (and flag for showing damaged inner temp plot)
        damage_severity = float(def_dam.get())
        damage_frequency = float(damage_frequency_var.get())
        show_damaged = dam_check_var.get() == "on"

        # more gathering, perhaps some hunting later. Bug hunting. ¦]
        therm_con = float(material_vars["thermCon"].get())
        density = float(material_vars["density"].get())
        spec_heat = float(material_vars["specHeat"].get())
        data_path = PROJECT_ROOT / "b_data" / f"{selected_tile_name}.npy"
        temp_data = np.load(data_path)
        t_max = float(temp_data[-1, 0])
        x_max = thickness_mm / 1000.0
        y_max = width_mm / 1000.0

        # load times have, increased ....
        # just a heads up to the user so they dont try clicking any other buttons, although they should be disabled
        # the buttons that is
        # hopefully the code will not disable the user
        plot_button.configure(text="Calculating...", state="disabled")
        main.update_idletasks()

        # solver takes time, so will call this once complete
        def finish_plot(x, y, t, u, inner_undamaged, inner_damaged):
            show_3d_gif(x, y, t, u, selected_tile_name)
            show_inner_temp_plot(t, inner_undamaged, inner_damaged)
            plot_button.configure(text="Plot", state="normal")

        # call the funcs 
        def run_solver():
            x, y, t, u = sor2d(
                t_max,
                nt,
                x_max,
                y_max,
                nx,
                ny,
                temp_data,
                therm_con,
                density,
                spec_heat,
                severity_perc=damage_severity,
                frequency_perc=damage_frequency
            )

            _, _, u_undamaged = calctemp(
                t_max,
                nt,
                x_max,
                nx,
                "crank",
                temp_data,
                therm_con,
                density,
                spec_heat,
            )
            inner_undamaged = u_undamaged[:, -1]

            inner_damaged = None
            if show_damaged:
                inner_damaged = u[:, :, -1].max(axis=1)

            main.after(
                0,
                lambda: finish_plot(x, y, t, u, inner_undamaged, inner_damaged),
            )
            
        # put solver into different thread so that gui doesnt overload
        threading.Thread(target=run_solver, daemon=True).start()

    # nice plot button
    plot_button = ctk.CTkButton(
        param_frame,
        text="Plot",
        command=plot_3d_temperature,
        width=140,
    )
    plot_button.pack(anchor="w", padx=40, pady=(16, 4))

# initialise dimension selection
dim_call(def_dim.get())




## diagram for point selection ##

# point select title
var_title = ctk.CTkLabel(
    main,
    text="Location Selection",
    font=ctk.CTkFont(family="Inter SemiBold", size=25),
).place(x=250, y=130)


# pane / section for diagram
# used some vars here for sizing so axis would maintain scale
size_y = int(200)
ratio = 722 / 453
size_x = int(np.rint(ratio * size_y))

# add a border to match the plots
selector_pane = ctk.CTkFrame(main, width=size_x + 12, height=size_y + 12, fg_color="#F6F7F9")
selector_pane.place(x=250, y=170)
selector_pane.pack_propagate(False)

# actual pane for diagram
diagram_pane = ctk.CTkFrame(selector_pane, width=size_x, height=size_y, fg_color="white")
diagram_pane.pack(padx=6, pady=6)
diagram_pane.pack_propagate(False)

# standard tkinter canvas inside the ctk frame
canvas = tk.Canvas(diagram_pane, width=size_x, height=size_y, bg="white", highlightthickness=0)
canvas.place(x=0, y=0)

# open image
img_path = PROJECT_ROOT / "gui" / "rocket_img.png"
diagram_img = Image.open(img_path)
diagram_img = diagram_img.resize((size_x, size_y))   # optional
diagram_tk = ImageTk.PhotoImage(diagram_img)

# build and place
canvas.create_image(0, 0, anchor="nw", image=diagram_tk)

# point data
points = {
    "502": (20, 100),
    "590": (95, 100),
    "597": (140, 81),
    "480": (140, 118),
    "468": (265, 100),
    "850": (49, 168),
    "711": (52, 192),
    "730": (62, 177),
}

dot_radius = 5
dot_items = {}
selected_point = {"name": "597"}   # default tile selection


# draw clickable dots
def select_point(name):

    # extract name
    selected_point["name"] = name

    # 'point_name' just used as a counter here
    for point_name, item_id in dot_items.items():
        canvas.itemconfig(item_id, fill="red")

    # change colour to show selection
    canvas.itemconfig(dot_items[name], fill="lime")

    # update caption to display selection
    selected_label.configure(text=f"Selected tile: {name}")

# build selection circles
for name, (x, y) in points.items():
    item = canvas.create_oval(
        x - dot_radius, y - dot_radius,
        x + dot_radius, y + dot_radius,
        fill="red",
        outline="black",
        width=1
    )
    dot_items[name] = item

    canvas.tag_bind(item, "<Button-1>", lambda event, n=name: select_point(n))


# build and place caption
selected_label = ctk.CTkLabel(
    main,
    text="Selected tile: 597",
    font=ctk.CTkFont(family="Inter Regular", size=14),
)
selected_label.place(x=250, y=385)

# init with default
select_point("597")


# big plot title
plot_title_var = ctk.StringVar(value="3D Result")

# not sure why i declared as a var above 
plot_heading = ctk.CTkLabel(
    main,
    textvariable=plot_title_var,
    font=ctk.CTkFont(family="Inter SemiBold", size=25),
)
plot_heading.place(x=620, y=130)

# build and place plot pane
plot_pane = ctk.CTkFrame(main, width=620, height=520, fg_color="#F6F7F9")
plot_pane.place(x=620, y=170)
plot_pane.pack_propagate(False)

# build and place splash for plot panes (whilst no plot)
plot_placeholder = ctk.CTkLabel(
    plot_pane,
    text="3D temperature plot will appear here",
    font=ctk.CTkFont(family="Inter Regular", size=16),
    text_color="#6B7280",
)
plot_placeholder.pack(expand=True)

# small plot title
inner_plot_title = ctk.CTkLabel(
    main,
    text="Inner Temperature",
    font=ctk.CTkFont(family="Inter SemiBold", size=18),
)
inner_plot_title.place(x=250, y=420)

# small plot pane build and place
inner_plot_pane = ctk.CTkFrame(main, width=320, height=220, fg_color="#F6F7F9")
inner_plot_pane.place(x=250, y=450)
inner_plot_pane.pack_propagate(False)

# small plot splash
inner_plot_placeholder = ctk.CTkLabel(
    inner_plot_pane,
    text="2D inner-temperature plot will appear here",
    font=ctk.CTkFont(family="Inter Regular", size=14),
    text_color="#6B7280",
    justify="center",
)
inner_plot_placeholder.pack(expand=True)

# small plot caption
inner_plot_summary_var = ctk.StringVar(value="Safe limit shown at 175 C°")

# build and place
inner_plot_summary = ctk.CTkLabel(
    main,
    textvariable=inner_plot_summary_var,
    font=ctk.CTkFont(size=12, slant="italic"),
    text_color="#5F5F5F",
    anchor="w",
    justify="left",
    padx=2,
)
inner_plot_summary.place(x=260, y=672)

# i think this is important
main.mainloop()