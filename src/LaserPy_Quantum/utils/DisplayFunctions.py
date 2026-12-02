from __future__ import annotations

from typing import TYPE_CHECKING

import matplotlib.pyplot as plt

from numpy import (
    ndarray,
    array, mod, mean,
    pi
)

from ..Constants import FIG_WIDTH, FIG_HEIGHT

if TYPE_CHECKING:
    from ..Components.Component import DataComponent

class DataRenderer:
    @staticmethod
    def render_2D(data_components: tuple[DataComponent,...], time_data: ndarray, keys: tuple[str,...]|None, title: str, compare:bool = False):
        """Internal helper: Handles the layout, subplots, and actual plotting."""
        ref = data_components[0]
        data_units = ref._simulation_data_units
        
        # Filter keys
        key_tuple = tuple(k for k in (keys or data_units.keys()) if k in data_units)
        
        plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT))
        rows = 1 + int(0.5 * len(key_tuple))
        
        for i, key in enumerate(key_tuple, 1):
            ax = plt.subplot(rows, 2, i)
            
            for data_component in data_components:
                y = array(data_component._simulation_data[key])
                x = time_data[-len(y):] # Match time to data length
                
                # Plotting configuration
                plot_type = data_component._plot_func_map[key]
                label = str(data_component) if compare else key
                
                # Execute the plot
                getattr(ax, plot_type)(x, y, label=label)

            # Standard Subplot Formatting
            ax.set_xlabel("Time (s)")
            ax.set_ylabel(f"{key.capitalize()} {data_units[key]}")
            ax.grid(True)
            ax.legend()

        plt.suptitle(title)
        plt.tight_layout()
        plt.show()

def display_class_instances_data(class_instances: tuple[DataComponent,...], time_data: ndarray, simulation_keys:tuple[str,...]|None=None):
    """display merged graph for comparision of same class members data"""
    class_type = type(class_instances[0])
    
    # Handle Error cases
    for instance in class_instances:
        if(isinstance(instance, class_type) == False):
            other_class= type(instance)
            print(f"{str(instance)} is of type {other_class.__name__} not of type {class_type.__name__}")
            return

    title = f"Comparison: {class_type.__name__}"
    DataRenderer.render_2D(class_instances, time_data, simulation_keys, title, compare=True)

# TODO: finallise and do proper clean up of helpers
def fast_scatter(x: ndarray, y: ndarray, c: ndarray|None=None, s: ndarray|None=None, title: str = "ScatterPlot"):
    fig, ax = plt.subplots(figsize=(10, 6))
    sc = ax.scatter(x, y, s=s, c=s, edgecolors='none', alpha=0.8)
    if(c is not None): 
        cbar = plt.colorbar(sc)
        cbar.set_label('Color Range')
    ax.set_title(title)
    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    
    plt.show()

def fast_density_plot(x:ndarray, y:ndarray, weights:ndarray|None = None, grid: int = 50):
    plt.figure(figsize=(10, 7))
    hb = plt.hexbin(x, y, C=weights, gridsize=grid, reduce_C_function= mean, mincnt=1)
    cb = plt.colorbar(hb)
    cb.set_label('Mean Intensity (C)')
    plt.title(f"Hexagonal Binning (Grid Size: {grid})")
    plt.xlabel("X Position")
    plt.ylabel("Y Position")
    
    plt.show()