# Copyright (c) IPython Development Team. BSD-3-Clause.
from base64 import b64decode
from contextlib import closing
from io import BytesIO

import pytest
from execnb.shell import CaptureShell


def test_inline_plot():
    pytest.importorskip("matplotlib")
    from PIL import Image

    setup = "%matplotlib inline\nimport matplotlib.pyplot as plt"
    draw = "plt.figure(facecolor='none'); plt.plot([1, 2, 3]);"
    with closing(CaptureShell(mpl_format="retina")) as shell:
        assert not shell.run(setup + "\nwith plt.ioff(): old = plt.plot([3, 2, 1])")
        held, plot = shell.run(draw + " plt.tick_params(labelcolor='black');")
        assert held["output_type"] == plot["output_type"] == "display_data"
        assert "needs_background" not in held["metadata"]
        assert plot["metadata"]["needs_background"] == "light"
        with Image.open(BytesIO(b64decode(plot["data"]["image/png"]))) as img:
            assert plot["metadata"]["image/png"] == {"width": img.width//2, "height": img.height//2}
        assert shell.run("assert not plt.get_fignums()") == []

    with closing(CaptureShell(mpl_format="svg")) as shell:
        shown, deferred = shell.run(setup + "\n" + draw + " plt.tick_params(labelcolor='white'); plt.show()\nwith plt.ioff(): plt.plot([4, 5])")
        assert all("<svg" in out["data"]["image/svg+xml"] for out in (shown, deferred))
        assert shown["metadata"]["needs_background"] == "dark"
        assert shell.run("assert not plt.get_fignums()") == []
