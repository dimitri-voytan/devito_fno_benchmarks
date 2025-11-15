import numpy as np
import pytest
from devito import norm
from devito.logger import info
from devito_fno_benchmarks.elastic_vti.vti_elastic_wavesolver import (
    VTIElasticWaveSolver,
)
from examples.seismic import demo_model, setup_geometry, seismic_args


def vti_elastic_setup(
    shape=(50, 50, 50),
    spacing=(15.0, 15.0, 15.0),
    tn=500.0,
    space_order=4,
    nbl=10,
    constant=False,
    **kwargs,
):
    # Fuse the acoustic tti and isotropic elastic models
    tti_model = demo_model(
        "layers-tti",
        space_order=space_order,
        shape=shape,
        nbl=nbl,
        dtype=kwargs.pop("dtype", np.float32),
        spacing=spacing,
    )
    elastic_model = demo_model(
        "layers-elastic",
        space_order=space_order,
        shape=shape,
        nbl=nbl,
        dtype=kwargs.pop("dtype", np.float32),
        spacing=spacing,
    )

    # Create a TTI elastic model using the layers tti parameters
    slices = tuple(slice(tti_model.nbl, -tti_model.nbl) for _ in range(tti_model.dim))
    for parameter in ["epsilon", "delta"]:
        # Test 4. Create a new physical parameter in the acoustic model from function
        elastic_model.update(parameter, getattr(tti_model, parameter).data[slices])

    # Source and receiver geometries
    geometry = setup_geometry(elastic_model, tn)

    # Create solver object to provide relevant operators
    solver = VTIElasticWaveSolver(
        elastic_model, geometry, space_order=space_order, **kwargs
    )
    return solver


def run(
    shape=(50, 50, 50),
    spacing=(20.0, 20.0, 20.0),
    tn=1000.0,
    space_order=4,
    nbl=40,
    autotune=False,
    constant=False,
    **kwargs,
):
    if len(shape) != 3:
        raise NotImplementedError("VTI Elastic only support 3D simulation")

    solver = vti_elastic_setup(
        shape=shape,
        spacing=spacing,
        nbl=nbl,
        tn=tn,
        space_order=space_order,
        constant=constant,
        **kwargs,
    )
    info("Applying Forward")
    # Define receiver geometry (spread across x, just below surface)
    rec1, rec2, v, tau, summary = solver.forward(autotune=autotune)
    return (summary.gflopss, summary.oi, summary.timings, [rec1, rec2, v, tau])
