'Inline Matplotlib figures for cell execution.'
# Copyright (c) IPython Development Team. BSD-3-Clause.
from functools import partial
from io import BytesIO
from struct import unpack_from

import matplotlib
from matplotlib import colors, pyplot as plt
from matplotlib._pylab_helpers import Gcf
from matplotlib.backend_bases import FigureCanvasBase
from matplotlib.backends import backend_agg
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
from matplotlib.figure import Figure

from .display import display

__all__ = ['FigureCanvas', 'new_figure_manager', 'new_figure_manager_given_figure', 'show', 'flush_figures',
    'print_figure', 'retina_figure', 'select_figure_format', 'configure_inline_support']


def new_figure_manager(num, *args, FigureClass=Figure, **kwargs): return new_figure_manager_given_figure(num, FigureClass(*args, **kwargs))


def new_figure_manager_given_figure(num, figure):
    manager = backend_agg.new_figure_manager_given_figure(num, figure)
    if matplotlib.is_interactive(): show._draw_called = True
    return manager


def _fetch_figure_metadata(fig):
    if colors.to_rgba(fig.get_facecolor())[3] < .5:
        ticks = [label.get_color() for ax in fig.axes for axis in (ax.xaxis, ax.yaxis) for label in axis.get_ticklabels()]
        light = colors.to_rgba_array(ticks)[:, :3].dot((.299, .587, .114)) > .5
        if light.size and (light == light[0]).all(): return {"needs_background": "dark" if light[0] else "light"}


def show(block=None):
    'Publish and close all open pyplot figures.'
    try:
        for manager in Gcf.get_all_fig_managers():
            fig = manager.canvas.figure
            display(fig, metadata=_fetch_figure_metadata(fig))
    finally:
        if Gcf.get_all_fig_managers(): plt.close("all")


show._draw_called = False


def flush_figures():
    if not show._draw_called: return
    try: show()
    finally: show._draw_called = False


def print_figure(fig, fmt="png"):
    if not fig.axes and not fig.lines: return
    dpi = fig.dpi
    if fmt == "retina": dpi,fmt = dpi*2,"png"
    buf = BytesIO()
    if fig.canvas is None: FigureCanvasBase(fig)
    fig.canvas.print_figure(buf, format=fmt, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor(), edgecolor=fig.get_edgecolor())
    data = buf.getvalue()
    return data.decode("utf-8") if fmt == "svg" else data


def retina_figure(fig):
    data = print_figure(fig, "retina")
    if data is None: return
    width,height = unpack_from(">II", data, data.index(b"IHDR")+4)
    return data, {"width": width//2, "height": height//2}


def select_figure_format(shell, fmt):
    fmts = shell.display_formatter.formatters
    for f in fmts.values(): f.pop(Figure, None)
    if fmt == "svg": fmts["image/svg+xml"].for_type(Figure, partial(print_figure, fmt="svg"))
    else: fmts["image/png"].for_type(Figure, retina_figure if fmt == "retina" else print_figure)


def configure_inline_support(shell, fmt=None):
    'Publish inline figures at the end of each cell.'
    if fmt is not None: shell._set_figure_format(fmt)
    matplotlib.interactive(True)
    plt.switch_backend("module://execnb.minipy.inline")
    if shell._inline_enabled: return
    shell.events.register("post_execute", flush_figures)
    shell._inline_enabled = True
    select_figure_format(shell, shell._figure_format)
