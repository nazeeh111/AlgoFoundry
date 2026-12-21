"""Build rational certificates for a sufficient filter gain."""
from dataclasses import asdict
from fractions import Fraction as F
from .envelope import bits,corner_depth
from .scan import check


def geometry(env):
    o=env.opt
    def scaled(x):
        return [str(F(v,o.denominator)) for v in x]
    return dict(spec=asdict(o.spec),real=str(o.real),row=scaled(o.row),dual=scaled(o.dual),
                negative=list(map(str,env.a)),positive=list(map(str,env.b)))


def package(plan):
    return dict(order=plan.order,lifts=[list(map(str,v)) for v in plan.lifts],
                radii=list(map(str,plan.radii)),required=str(plan.required))


def construct(env,plan,ordinary=False,corners=False):
    item=package(plan)
    item["translated"]=not ordinary
    requirement=env.triangle() if ordinary else plan.required
    if ordinary:
        check(plan==env.independent(),"ordinary guarantee")
        item["triangle"]=str(requirement)
    if corners:
        depth,witnesses=corner_depth(env,plan,not ordinary)
        item["failed_corners"]=witnesses
    else:
        depth=bits(requirement)
    row=env.apply(plan,1<<depth,not ordinary)
    check(row["success"],"failed guarantee")
    return dict(item,bits=depth,**row)
