from devito import Eq, Operator, VectorTimeFunction, TensorTimeFunction
from devito import div, grad
from .stiffness import SeismicStiffness


def src_rec(v, tau, model, geometry):
    """
    Source injection and receiver interpolation
    """
    # Source symbol with input wavelet
    src = geometry.src

    # The source injection term
    src_term_v = []
    src_term_t = []
    src_term_t += src.inject(field=tau.forward[0, 0], expr=src)
    src_term_t += src.inject(field=tau.forward[1, 1], expr=src)
    src_term_t += src.inject(field=tau.forward[2, 2], expr=src)

    return src_term_v, src_term_t


def ForwardOperator(model, geometry, space_order=4, save=False, **kwargs):
    """
    Construct method for the  modelling operator in an elastic media.

    Parameters
    ----------
    model : Model
        Object containing the physical parameters.
    geometry : AcquisitionGeometry
        Geometry object that contains the source (SparseTimeFunction) and
        receivers (SparseTimeFunction) and their position.
    space_order : int, optional
        Space discretization order.
    save : int or Buffer
        Saving flag, True saves all time steps, False saves three buffered
        indices (last three time steps). Defaults to False.
    """

    v = VectorTimeFunction(
        name="v",
        grid=model.grid,
        save=geometry.nt if save else None,
        space_order=space_order,
        time_order=1,
    )
    tau = TensorTimeFunction(
        name="tau",
        grid=model.grid,
        save=geometry.nt if save else None,
        space_order=space_order,
        time_order=1,
    )

    lam, mu, b, epsilon, delta = (
        model.lam,
        model.mu,
        model.b,
        model.epsilon,
        model.delta,
    )

    vp = (b * (lam + 2 * mu)) ** (1 / 2.0)
    vs = (b * lam) ** (1 / 2.0)
    rho = 1 / b

    C = SeismicStiffness(
        model.grid.dim, vp, vs=vs, rho=1 / b, epsilon=epsilon, delta=delta
    )

    src_term_v, src_term_t = src_rec(v, tau, model, geometry)

    # Equation
    u_v = Eq(v.forward, model.damp * (v + geometry.dt / rho * div(tau)))

    e = 1 / 2 * (grad(v.forward) + grad(v.forward).transpose(inner=False))
    u_t = Eq(tau.forward, model.damp * (tau + geometry.dt * C.prod(e)))

    op = Operator([u_v] + src_term_v + [u_t] + src_term_t, subs=model.grid.spacing_map)

    return op
